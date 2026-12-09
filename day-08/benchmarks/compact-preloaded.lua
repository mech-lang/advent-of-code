-- Repeat the compact indexed solver with alternating in-memory inputs.
-- The timing driver uses the macOS monotonic clock.
local ffi = require("ffi")
ffi.cdef[[uint64_t clock_gettime_nsec_np(int clock_id);]]
local clock_monotonic = 6
local floor, sqrt = math.floor, math.sqrt

local function seed_index(position, size)
    while position > size do
        local distance = position - size
        local step = floor(sqrt(2 * distance))
        local bound = floor(step / 2) * (step + 1) + step % 2 * floor((step + 1) / 2)
        local previous
        if distance <= bound then
            previous = step + (bound - distance)
        else
            previous = 2 * (step + 1) - (distance - bound)
        end
        if previous >= position then return position end
        position = previous
    end
    return position
end

local function password(seed, first, length)
    local size = #seed
    local letters = {}
    for offset = 0, length - 1 do
        local index = seed_index(first + offset, size)
        letters[#letters + 1] = seed:sub(index, index)
    end
    return table.concat(letters)
end

local function solve(input)
    local fields = {}
    for row in input:gmatch("[^\r\n]+") do
        local field = row:match("(%S+)%s*$")
        if field then fields[#fields + 1] = field end
    end
    assert(#fields == 3)
    local seed, start, length = fields[1], tonumber(fields[2]), tonumber(fields[3])
    assert(start and start > 0 and length and length >= 0 and (#seed >= 2 or length == 0))
    return password(seed, start, length) .. "\n" .. password(seed, start + 100000000000000, length)
end

local input = {io.read("*a")}
local alternate = assert(io.open(assert(os.getenv("MECH_TEXT_ALTERNATE")), "rb"))
input[2] = alternate:read("*a")
alternate:close()
local batch = assert(tonumber(os.getenv("MECH_TEXT_BATCH")))
assert(batch > 0 and batch % 2 == 0)
local first, second = solve(input[1]), solve(input[2])
io.write(first, "\n", second, "\n")
local expected = (first:byte() + second:byte()) * (batch / 2)

local function sweep()
    local sum = 0
    for i = 1, batch do
        local result = solve(input[(i - 1) % 2 + 1])
        sum = sum + result:byte()
    end
    assert(sum == expected)
end

for _ = 1, 5 do sweep() end
for _ = 1, 31 do
    local start = ffi.C.clock_gettime_nsec_np(clock_monotonic)
    sweep()
    local elapsed = ffi.C.clock_gettime_nsec_np(clock_monotonic) - start
    io.write(string.format("%.0f\n", tonumber(elapsed)))
end
