local max_id = "18446744073709551615"

local function solve(input, both)
    local ids, counts = {}, {}
    for line, newline in input:gmatch("([^\n]+)(\n?)") do
        if newline == "\n" then line = line:gsub("\r$", "") end
        local id = line:match("^0*(%d+)$")
        if id and (#id < #max_id or (#id == #max_id and id <= max_id)) then
            if counts[id] == nil then
                ids[#ids + 1] = id
                counts[id] = 0
            end
            counts[id] = counts[id] + 1
        end
    end
    table.sort(ids, function(left, right)
        if counts[left] ~= counts[right] then return counts[left] > counts[right] end
        if #left ~= #right then return #left < #right end
        return left < right
    end)
    assert(#ids >= 3, "expected at least three distinct IDs")
    local function product(first, step)
        local result = 1ULL
        for index = first, first + 2 * step, step do
            local id = ids[index]
            local word = 0ULL
            for place = 1, #id do
                word = word * 10ULL + (id:byte(place) - 48)
            end
            assert(word == 0ULL or result <= 18446744073709551615ULL / word, "ID product exceeds u64")
            result = result * word
        end
        return (tostring(result):gsub("ULL$", ""))
    end
    local top = product(1, 1)
    if both then return top .. "\n" .. product(#ids, -1) end
    return top
end

local both = arg[1] == "both"
local input = assert(io.read("*a"))
local batch = tonumber(os.getenv("MECH_TEXT_BATCH"))
if not batch then
    io.write(solve(input, both), "\n")
    assert(io.flush())
    return
end

assert(batch > 0 and batch % 2 == 0)
local ffi = require("ffi")
ffi.cdef[[uint64_t clock_gettime_nsec_np(int clock_id);]]
local clock_monotonic = 6
local alternate = assert(io.open(assert(os.getenv("MECH_TEXT_ALTERNATE")), "rb"))
local inputs = {input, alternate:read("*a")}
alternate:close()
local first, second = solve(inputs[1], both), solve(inputs[2], both)
io.write(first, "\n", second, "\n")
local expected = (first:byte() + second:byte()) * (batch / 2)

local function sweep()
    local sum = 0
    for i = 1, batch do
        sum = sum + solve(inputs[(i - 1) % 2 + 1], both):byte()
    end
    assert(sum == expected)
end

for _ = 1, 5 do sweep() end
for _ = 1, tonumber(os.getenv("MECH_TEXT_SAMPLES")) or 31 do
    local start = ffi.C.clock_gettime_nsec_np(clock_monotonic)
    sweep()
    local elapsed = ffi.C.clock_gettime_nsec_np(clock_monotonic) - start
    io.write(string.format("%.0f\n", tonumber(elapsed)))
end
