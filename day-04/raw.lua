local palette = {
    [string.byte("?")] = 0,
    [string.byte("r")] = 1,
    [string.byte("o")] = 2,
    [string.byte("y")] = 3,
    [string.byte("g")] = 4,
    [string.byte("b")] = 5,
    [string.byte("v")] = 6,
}

local function line_cost(line)
    local codes, positions = {}, {}
    for index = 1, #line do
        local color = assert(palette[line:byte(index)])
        codes[index] = color
        if color ~= 0 then
            positions[#positions + 1] = index
        end
    end

    local gaps = {}
    for _, first in ipairs(positions) do
        local color = codes[first]
        for _, second in ipairs(positions) do
            if second > first and codes[second] ~= color then
                gaps[#gaps + 1] = second - first
            end
        end
    end

    local periods = {}
    for period = 1, #line do
        local conflicts = 0
        for _, gap in ipairs(gaps) do
            if gap % period == 0 then
                conflicts = conflicts + 1
            end
        end
        if conflicts == 0 then
            periods[#periods + 1] = period
        end
    end
    return periods[1] or 0
end

local function joined_cost(barcode)
    if #barcode == 0 then
        return 0
    end
    local codes, known = {}, {}
    for index = 1, #barcode do
        local color = assert(palette[barcode:byte(index)])
        codes[index] = color
        if color ~= 0 then
            known[#known + 1] = index
        end
    end

    local probes = math.min(#known, 32)
    for period = 1, #codes do
        local conflicts = 0
        for k = 1, probes do
            local index = known[k]
            local other = codes[index + period]
            if other and other ~= 0 and other ~= codes[index] then
                conflicts = 1
                break
            end
        end
        if conflicts == 0 then
            local keys = {}
            for k, index in ipairs(known) do
                keys[k] = 6 * (index % period) + codes[index] - 1
            end
            table.sort(keys)
            for index = 2, #keys do
                local previous, current = keys[index - 1], keys[index]
                if previous ~= current and math.floor(previous / 6) == math.floor(current / 6) then
                    conflicts = conflicts + 1
                end
            end
            if conflicts == 0 then
                return period
            end
        end
    end
    error("the barcode length is always a compatible period")
end

local part = assert(tonumber(arg[1]), "supply the part number")
local document = io.read("*a"):gsub("\r\n", "\n")
if part == 1 then
    local sum = 0
    for line in (document .. "\n"):gmatch("([^\n]*)\n") do
        sum = sum + line_cost(line)
    end
    print(sum)
else
    assert(part == 2, "supply part 1 or 2")
    print(joined_cost((document:gsub("\n", ""))))
end
