local input = assert(io.read("*a"))
local max_id = "18446744073709551615"
local ids, counts = {}, {}
local keys = {}

for line, newline in input:gmatch("([^\n]+)(\n?)") do
    if newline == "\n" then line = line:gsub("\r$", "") end
    local id = line:match("^0*(%d+)$")
    if id and (#id < #max_id or (#id == #max_id and id <= max_id)) then
        if counts[id] == nil then
            ids[#ids + 1] = id
            counts[id] = 0
        end
        keys[#keys + 1] = id
    end
end

for _, bin in ipairs(ids) do
    local count = 0
    for _, key in ipairs(keys) do
        if key == bin then count = count + 1 end
    end
    counts[bin] = count
end

table.sort(ids, function(left, right)
    if counts[left] ~= counts[right] then return counts[left] > counts[right] end
    if #left ~= #right then return #left < #right end
    return left < right
end)

assert(#ids >= 3, "expected at least three distinct IDs")
local function product(first, step)
    local result = 1ULL
    for i = first, first + 2 * step, step do
        local n = 0ULL
        for j = 1, #ids[i] do n = n * 10ULL + (ids[i]:byte(j) - 48) end
        assert(n == 0ULL or result <= 18446744073709551615ULL / n, "ID product exceeds u64")
        result = result * n
    end
    return (tostring(result):gsub("ULL$", ""))
end

local most = product(1, 1)
if arg[1] == "--both-parts" then
    local least = product(#ids, -1)
    io.write(most, "\n", least, "\n")
else
    io.write(most, "\n")
end
assert(io.flush())
