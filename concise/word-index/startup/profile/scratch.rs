use alloc::alloc::{AllocError, Allocator, Global, Layout};
use core::{cell::Cell, ptr::NonNull, mem::MaybeUninit};
const SPACE: usize=64*1024;
#[repr(align(64))]
pub struct Space(pub [MaybeUninit<u8>;SPACE]);
pub struct Arena {
    base: *mut u8,
    cursor: Cell<usize>,
}
impl Arena{
    pub fn new(space:&mut Space)->Self{Self{base:space.0.as_mut_ptr().cast(),cursor:Cell::new(0)}}
    pub fn allocator(&self)->Local{Local(self)}
}
#[derive(Clone,Copy,Default)]
pub struct Local(*const Arena);
impl Local {
    fn here(self,p:NonNull<u8>)->bool{
        !self.0.is_null() && p.as_ptr().addr().wrapping_sub(unsafe { (*self.0).base }.addr())<SPACE
    }
}
unsafe impl Allocator for Local {
    fn allocate(&self,l:Layout)->Result<NonNull<[u8]>,AllocError>{
        if l.align()<=64 && !self.0.is_null(){
            let a=unsafe { &*self.0 };
            let at=(a.cursor.get()+l.align()-1) & !(l.align()-1);
            if at+l.size()<=SPACE {
                a.cursor.set(at+l.size());
                return Ok(NonNull::slice_from_raw_parts(unsafe {NonNull::new_unchecked(a.base.add(at))},l.size()))
            }
        }
        Global.allocate(l)
    }
    unsafe fn deallocate(&self,p:NonNull<u8>,l:Layout){
        if !self.here(p) { unsafe {Global.deallocate(p,l)} }
    }
    unsafe fn grow(&self,p:NonNull<u8>,l:Layout,n:Layout)->Result<NonNull<[u8]>,AllocError>{
        if !self.here(p){return unsafe { Global.grow(p,l,n) }}
        let a=unsafe { &*self.0 };
        let at=p.as_ptr().addr()-a.base.addr();
        if n.align()<=l.align() && at+l.size()==a.cursor.get() && at+n.size()<=SPACE{
            a.cursor.set(at+n.size());
            return Ok(NonNull::slice_from_raw_parts(p,n.size()))
        }
        let q=self.allocate(n)?;
        unsafe {core::ptr::copy_nonoverlapping(p.as_ptr(),q.as_ptr().cast::<u8>(),l.size())};
        Ok(q)
    }
}
pub type Words=alloc::vec::Vec<u64,Local>;
pub fn existing(v:alloc::vec::Vec<u64>)->Words{
    let (p,n,c)=v.into_raw_parts();
    unsafe { Words::from_raw_parts_in(p,n,c,Local::default()) }
}
pub fn export(v:Words)->alloc::vec::Vec<u64>{v.as_slice().to_vec()}
pub fn take(v:&mut Words)->Words{core::mem::replace(v,Words::new_in(Local::default()))}
