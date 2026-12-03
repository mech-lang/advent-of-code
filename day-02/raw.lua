local offsets = { r = 0, o = 1, y = 2, g = 3, b = 4, v = 5 }
local program = (io.read("*a"):gsub("\r?\n", ""))
local waypoints = { 0 }

for i = 1, #program do
    waypoints[i + 1] = assert(offsets[program:sub(i, i)], "invalid waypoint color")
end

local wraps = 0
for i = 2, #waypoints do
    if waypoints[i] <= waypoints[i - 1] then
        wraps = wraps + 1
    end
end

io.write(6 * wraps + waypoints[#waypoints], "\n")
