local input = assert(io.read("*a"))
local histogram = {}

for key in input:gmatch("[^\r\n]+") do
    histogram[key] = (histogram[key] or 0) + 1
end

local ids = {}
for id in pairs(histogram) do
    ids[#ids + 1] = id
end
table.sort(ids, function(left, right)
    if histogram[left] == histogram[right] then return left < right end
    return histogram[left] > histogram[right]
end)

assert(#ids >= 3, "expected at least three distinct IDs")
local product = 1
for i = 1, 3 do product = product * assert(tonumber(ids[i])) end
io.write(string.format("%.0f\n", product == 0 and 0 or product))
assert(io.flush())
