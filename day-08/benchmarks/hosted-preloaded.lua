-- Day 8 Part 1 for the ASCII, exact-integer benchmark inputs.
local floor, sqrt = math.floor, math.sqrt

local function copy_source(distance)
    local n = floor(sqrt(2 * distance))
    local boundary = floor(n / 2) * (n + 1) + (n % 2) * floor((n + 1) / 2)
    if distance <= boundary then
        local lag = boundary - distance
        return n + lag, lag
    end
    local used = distance - boundary
    return 2 * (n + 1) - used, n + 1 - used
end

local function indexed(seed, first, last)
    local chars = {}
    for position = first, last do
        local index = position
        while index > #seed do
            index = copy_source(index - #seed)
        end
        chars[#chars + 1] = seed:sub(index, index)
    end
    return table.concat(chars)
end

local function prefix(seed, first, last, flipped)
    local step = 1
    while #seed < last do
        seed = seed .. seed:sub(step, 2 * step - 1):reverse()
        step = step + 1
    end
    local word = seed:sub(first, last)
    return flipped and word:reverse() or word
end

local function number(text)
    assert(text:match("^%d+$"), "invalid decimal field")
    return assert(tonumber(text))
end

local function solve(input)
    local fields = {}
    for line in input:gmatch("[^\n]+") do
        line = line:gsub("\r$", "")
        if #line > 0 then
            fields[#fields + 1] = assert(line:match("(%S+)%s*$"), "empty field")
        end
    end
    assert(#fields == 3, "expected three fields")

    local seed = fields[1]
    local start, length = number(fields[2]), number(fields[3])
    local span = math.max(0, length - 1)
    local last = start + span
    assert(start > 0 and last <= 9007199254740991)
    assert(#seed >= 2 or length == 0 or last <= 2)
    if length == 0 then
        return "\n"
    end

    local first, flipped = start, false
    if floor(first / 16) > length then
        while first > #seed do
            local source, lag = copy_source(first - #seed)
            if lag < span then
                break
            end
            first, flipped = source - span, not flipped
        end
    end
    local ending = first + span
    local word
    if floor(first / 16) <= length and ending <= 4294967295 then
        word = prefix(seed, first, ending, flipped)
    else
        word = indexed(seed, start, last)
    end
    return word .. "\n"
end

local ffi = require("ffi")
ffi.cdef[[
    typedef struct { long tv_sec; long tv_nsec; } benchmark_timespec;
    int clock_gettime(int clock_id, benchmark_timespec *time);
]]
local clock_type = ffi.os == "OSX" and 6 or 1
local current_time = ffi.new("benchmark_timespec[1]")
local function now()
    assert(ffi.C.clock_gettime(clock_type, current_time) == 0)
    return tonumber(current_time[0].tv_sec) * 1000000000 + tonumber(current_time[0].tv_nsec)
end

local input1 = io.read("*a")
local file = assert(io.open(arg[1], "rb"))
local input2 = file:read("*a")
file:close()
local count = assert(tonumber(arg[2]))
assert(count > 0 and count % 2 == 0)
local answer1, answer2 = solve(input1), solve(input2)
io.write(answer1, answer2)
local function batch()
    local checksum = 0
    for i = 1, count / 2 do
        local a, b = solve(input1), solve(input2)
        checksum = checksum + a:byte(1) + b:byte(1)
    end
    return checksum
end
local expected = (answer1:byte(1) + answer2:byte(1)) * count / 2
for i = 1, 5 do
    assert(batch() == expected)
end
local samples = {}
for i = 1, 31 do
    local started = now()
    local result = batch()
    samples[i] = now() - started
    assert(result == expected)
end
for _, ns in ipairs(samples) do
    io.write(("%.0f\n"):format(ns))
end
