local function sort_indices(primary, keys, descending)
    local order = {}
    for i = 1, #primary do order[i] = i end
    table.sort(order, function(left, right)
        if primary[left] ~= primary[right] then
            if descending then return primary[left] > primary[right] end
            return primary[left] < primary[right]
        end
        if keys[left] ~= keys[right] then return keys[left] < keys[right] end
        return left < right
    end)
    return order
end

local input = assert(io.read("*a"))
local keys, zeros = {}, {}
for key in input:gmatch("[^\r\n]+") do
    keys[#keys + 1] = key
    zeros[#zeros + 1] = 0
end
local by_key = sort_indices(zeros, keys, false)
local sorted = {}
for i = 1, #by_key do sorted[i] = keys[by_key[i]] end
local bins = {}
for i = 1, #sorted do
    if i == 1 or sorted[i] ~= sorted[i - 1] then bins[#bins + 1] = sorted[i] end
end
local counts = {}
for i = 1, #bins do
    local bin, count = bins[i], 0
    for j = 1, #keys do
        if keys[j] == bin then count = count + 1 end
    end
    counts[i] = count
end
assert(#bins >= 3, "expected at least three distinct integers")
local order = sort_indices(counts, bins, true)
local product = 1
for i = 1, 3 do product = product * assert(tonumber(bins[order[i]])) end
io.write(string.format("%.0f\n", product == 0 and 0 or product))
assert(io.flush())
