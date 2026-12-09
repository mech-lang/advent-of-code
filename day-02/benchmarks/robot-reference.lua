local offsets = {
    [string.byte("r")] = 0, [string.byte("o")] = 1,
    [string.byte("y")] = 2, [string.byte("g")] = 3,
    [string.byte("b")] = 4, [string.byte("v")] = 5,
}

local function join(input)
    local length = #input
    local first_break = input:find("\n", 1, true)
    if not first_break then
        return input, length
    end
    if first_break == length then
        if input:byte(length - 1) == 13 then
            length = length - 1
        end
        return input, length - 1
    end
    local joined = input:gsub("\r?\n", "")
    return joined, #joined
end

local function part_one(input)
    local program, length = join(input)
    local current, wraps = 0, 0
    for i = 1, length do
        local next_offset = assert(offsets[program:byte(i)])
        if next_offset <= current then
            wraps = wraps + 1
        end
        current = next_offset
    end
    return 6 * wraps + current
end

local function part_two(input)
    local program, length = join(input)
    local order = "oygbv"
    for offset = 1, #order do
        if program:find(order:sub(offset, offset), 1, true) then
            return 6 * length - (6 - offset)
        end
    end
    return 6 * length
end

local solve = assert(({part_one, part_two})[tonumber(arg[1])])
io.write(solve(io.read("*a")), "\n")
