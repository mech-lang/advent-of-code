use std::io::{self, Read};

fn color_offset(color: u8) -> io::Result<u64> {
    match color {
        b'r' => Ok(0),
        b'o' => Ok(1),
        b'y' => Ok(2),
        b'g' => Ok(3),
        b'b' => Ok(4),
        b'v' => Ok(5),
        _ => Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "invalid waypoint color",
        )),
    }
}

fn main() -> io::Result<()> {
    let mut program = String::new();
    io::stdin().read_to_string(&mut program)?;

    let mut waypoints = Vec::with_capacity(program.len() + 1);
    waypoints.push(0);
    for color in program.lines().flat_map(str::bytes) {
        waypoints.push(color_offset(color)?);
    }

    let wraps = waypoints
        .windows(2)
        .filter(|pair| pair[1] <= pair[0])
        .count() as u64;
    let distance = 6 * wraps + waypoints[waypoints.len() - 1];
    println!("{distance}");
    Ok(())
}
