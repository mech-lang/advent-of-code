local floor = math.floor

local function decimal_octal(n)
    local display, place = 0, 1
    while n > 0 do
        local quotient = floor(n / 8)
        display = display + (n - quotient * 8) * place
        place, n = place * 10, quotient
    end
    return display
end

local function buttons(input)
    local operations, small_only = {}, true
    for button in input:gmatch("%[([^%]]+)%]") do
        local digit = tonumber(button)
        local prefix = button:sub(1, 1)
        local apply
        if digit then
            small_only = small_only and #button == 1
            local place = 10 ^ #button
            apply = function(n) return n * place + digit end
        elseif prefix == "*" then
            local factor = assert(tonumber(button:sub(2)))
            small_only = small_only and factor <= 9
            apply = function(n) return n * factor end
        elseif prefix == "/" then
            local divisor = assert(tonumber(button:sub(2)))
            assert(divisor > 0)
            apply = function(n) return floor(n / divisor) end
        elseif button == "oct" then
            apply = decimal_octal
        elseif button == "bksp" then
            apply = function(n) return floor(n / 10) end
        else
            local from, to = button:match("^(%d+)%->(%d+)$")
            assert(from and to)
            if #from == 1 and #to == 1 then
                local plain, padded = {}, {}
                for pair = 0, 99 do
                    plain[pair] = tonumber((tostring(pair):gsub(from, to)))
                    padded[pair] = tonumber((string.format("%02d", pair):gsub(from, to)))
                end
                apply = function(n)
                    if n < 100 then return plain[n] end
                    if n < 10000 then
                        local high = floor(n / 100)
                        return plain[high] * 100 + padded[n - high * 100]
                    end
                    return tonumber((tostring(n):gsub(from, to)))
                end
            else
                small_only = false
                apply = function(n) return tonumber((tostring(n):gsub(from, to))) end
            end
        end
        operations[#operations + 1] = apply
    end
    return operations, small_only
end

local function reachable(operations, cap, rounds)
    local seen, queue = {[0] = true}, {0}
    local first, last, sum, first_three = 1, 1, 0, 0
    for round = 1, rounds do
        local tail = last
        for k = 1, #operations do
            local press = operations[k]
            for i = first, last do
                local value = press(queue[i])
                if value <= cap and not seen[value] then
                    seen[value] = true
                    tail = tail + 1
                    queue[tail] = value
                    sum = sum + value
                end
            end
        end
        if round <= 3 then first_three = sum end
        if tail == last then break end
        first, last = last + 1, tail
    end
    return sum, first_three
end

local function solve(input, part1)
    local keys, small_only = buttons(input)
    if part1 then
        local first = reachable(keys, math.huge, 3)
        return tostring(first)
    end
    local second, first = reachable(keys, 9999, 10000)
    -- Single-digit operations cannot reach four digits in three presses.
    if not small_only then first = reachable(keys, math.huge, 3) end
    return first .. "\n" .. second
end

local part1 = arg[1] == "part1"
local input = assert(io.read("*a"))
local batch = tonumber(os.getenv("MECH_TEXT_BATCH"))
if not batch then
    io.write(solve(input, part1), "\n")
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
local first, second = solve(inputs[1], part1), solve(inputs[2], part1)
io.write(first, "\n", second, "\n")
local expected = (first:byte() + second:byte()) * (batch / 2)

local function sweep()
    local sum = 0
    for i = 1, batch do
        sum = sum + solve(inputs[(i - 1) % 2 + 1], part1):byte()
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
