local abs = math.abs
local function update(row, key, change)
    local value = (row[key] or 0) + change
    if abs(value) <= 1e-12 then row[key] = nil else row[key] = value end
end

local function pair(word)
    local comma = assert(word:find(",", 1, true))
    return assert(tonumber(word:sub(1, comma-1))), assert(tonumber(word:sub(comma+1)))
end

local function solve(input)
    local echelon, position = {}, {}
    local ordinal = 0
    for line in input:gmatch("[^\r\n]+") do
        local name, operator, tail = line:match("^(%S+) is (%S+) (.+)$")
        local coefficients, x, y = {[name]=1}, 0, 0
        if operator == "at" then
            x, y = pair(tail)
        elseif operator == "between" then
            local left, right = tail:match("^(%S+) and (%S+)$")
            coefficients[name] = 2
            update(coefficients,left,-1)
            update(coefficients,right,-1)
        else
            local ref = tail:match("^from (%S+)$")
            x, y = pair(operator)
            update(coefficients,ref,-1)
        end

        while true do
            local previous, at
            for key in pairs(coefficients) do
                local order = position[key]
                if order and (not at or order < at) then
                    previous, at = key, order
                end
            end
            if not previous then break end
            local factor, pivot = coefficients[previous], echelon[previous]
            coefficients[previous] = nil
            for key, value in pairs(pivot[1]) do
                update(coefficients,key,-factor*value)
            end
            x, y = x-factor*pivot[2], y-factor*pivot[3]
        end

        local pivot = coefficients[name] and name
        if not pivot then
            local largest = 0
            for key, value in pairs(coefficients) do
                local magnitude = abs(value)
                if magnitude > largest or (magnitude == largest and key < pivot) then
                    pivot, largest = key, magnitude
                end
            end
        end
        if pivot then
            local factor = coefficients[pivot]
            coefficients[pivot] = nil
            for key, value in pairs(coefficients) do
                coefficients[key] = value/factor
            end
            ordinal = ordinal + 1
            echelon[pivot] = {coefficients,x/factor,y/factor}
            position[pivot] = ordinal
        else
            assert(abs(x)<1e-8 and abs(y)<1e-8, "inconsistent rules")
        end
    end

    local points = {}
    local function evaluate(name)
        local known = points[name]
        if known then return known[1], known[2] end
        local expr = echelon[name]
        -- Zero values for free variables give a particular solution.
        if not expr then return 0, 0 end
        local x, y = expr[2], expr[3]
        for key, value in pairs(expr[1]) do
            local dx, dy = evaluate(key)
            x, y = x-value*dx, y-value*dy
        end
        points[name] = {x,y}
        return x, y
    end

    local function format(name)
        local x, y = evaluate(name)
        return (string.format("%.0f,%.0f",x,y):gsub("%-0","0"))
    end
    return format("SHOVEL") .. "\n" .. format("X")
end

local text = io.read("*a")
if not arg[1] then
    print(solve(text))
    return
end

local ffi = require("ffi")
ffi.cdef("uint64_t clock_gettime_nsec_np(int);")
local clock = ffi.C.clock_gettime_nsec_np
local batch, samples = assert(tonumber(arg[1])), assert(tonumber(arg[3]))
local alternate_file = assert(io.open(arg[2], "rb"))
local alternate = alternate_file:read("*a")
alternate_file:close()
local inputs = {text, alternate}
local answers = {solve(text), solve(alternate)}
print(answers[1])
print(answers[2])
local function replay()
    local witness = 0
    for index = 1, batch do
        local answer = solve(inputs[1 + index % 2])
        witness = witness + answer:byte(1)
    end
    assert(witness == (answers[1]:byte(1) + answers[2]:byte(1)) * batch / 2)
end
for _ = 1, 5 do replay() end
for _ = 1, samples do
    local start = clock(8)
    replay()
    print(tonumber(clock(8) - start))
end
