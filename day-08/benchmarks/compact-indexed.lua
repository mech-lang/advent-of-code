local floor, sqrt = math.floor, math.sqrt
local fields = {}
for row in io.read("*a"):gmatch("[^\r\n]+") do
    local field = row:match("(%S+)%s*$")
    if field then fields[#fields + 1] = field end
end

assert(#fields == 3)
local seed, start, length = fields[1], tonumber(fields[2]), tonumber(fields[3])
assert(start and start > 0 and length and length >= 0 and (#seed >= 2 or length == 0))

local size = #seed
local function seed_index(position)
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

local function password(first)
    local letters = {}
    for offset = 0, length - 1 do
        local index = seed_index(first + offset)
        letters[#letters + 1] = seed:sub(index, index)
    end
    return table.concat(letters)
end

io.write(password(start), "\n", password(start + 100000000000000), "\n")
