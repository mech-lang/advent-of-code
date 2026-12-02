local input = assert(io.read("*a"))
local histogram = {}

for key in input:gmatch("[^\r\n]+") do
    histogram[key] = (histogram[key] or 0) + 1
end

local counts = {}
for _, count in pairs(histogram) do
    counts[#counts + 1] = count
end
table.sort(counts, function(left, right) return left > right end)

assert(#counts >= 3, "expected at least three distinct integers")
io.write(string.format("%.0f\n", counts[1] * counts[2] * counts[3]))
assert(io.flush())
