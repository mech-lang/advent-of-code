-- Count all rotations using the same clockwise edge rule as the Mech entry.
local bit = require("bit")
local ffi = require("ffi")
local band, bor, rshift, lshift = bit.band, bit.bor, bit.rshift, bit.lshift

local text = assert(io.read("*a"))
local lines, width = {}, 0
local terminated = text:sub(-1) == "\n" and text or text .. "\n"
for line in terminated:gmatch("([^\n]*)\n") do
  line = line:gsub("\r$", "")
  lines[#lines + 1] = line
  width = math.max(width, #line)
end
local height = #lines
local extent = math.min(width, height)

local function count_sparse(columns, row_starts)
  local cells = ffi.new("uint8_t[?]", width * height)
  for y = 0, height - 1 do
    for i = row_starts[y], row_starts[y + 1] - 1 do
      cells[y * width + columns[i]] = 1
    end
  end
  local total = 0
  for y = 0, height - 2 do
    local first_a, end_a = row_starts[y], row_starts[y + 1]
    if first_a ~= end_a then
      for v = y, math.min(height - 2, y + width - 1) do
        local down = v - y
        local lower, upper = row_starts[v], row_starts[v]
        local end_b = row_starts[v + 1]
        if lower ~= end_b then
          local limit = height - v - 1
          for a = first_a, end_a - 1 do
            local x = columns[a]
            if x >= down then
              while lower < end_b and columns[lower] <= x do
                lower = lower + 1
              end
              while upper < end_b and columns[upper] <= x + limit do
                upper = upper + 1
              end
              for b = lower, upper - 1 do
                local u = columns[b]
                local across = u - x
                if cells[(y + across) * width + x - down] ~= 0
                    and cells[(v + across) * width + u - down] ~= 0 then
                  total = total + 1
                end
              end
            end
          end
        end
      end
    end
  end
  return total
end

local function popcount(x)
  x = x - band(rshift(x, 1), 0x55555555)
  x = band(x, 0x33333333) + band(rshift(x, 2), 0x33333333)
  x = band(x + rshift(x, 4), 0x0f0f0f0f)
  x = x + rshift(x, 8)
  x = x + rshift(x, 16)
  return band(x, 63)
end

local function count_packed(columns, row_starts)
  local active = math.floor((width + 31) / 32)
  local stride = (active + 1) * height
  local shifts = math.min(extent, 32)
  local data = ffi.new("int32_t[?]", stride * shifts)
  for y = 0, height - 1 do
    for i = row_starts[y], row_starts[y + 1] - 1 do
      local x = columns[i]
      local word = rshift(x, 5) * height + y
      data[word] = bor(data[word], lshift(1, band(x, 31)))
    end
  end
  for shift = 1, shifts - 1 do
    local previous = (shift - 1) * stride
    local current = shift * stride
    for i = 0, active * height - 1 do
      data[current + i] = bor(rshift(data[previous + i], 1),
                             lshift(data[previous + i + height], 31))
    end
  end

  local offset = {}
  for x = 0, extent - 1 do
    offset[x] = band(x, 31) * stride + rshift(x, 5) * height
  end

  local total = 0
  for span = 1, extent - 1 do
    local rows = height - span
    local planes = math.floor((width - span + 31) / 32)
    for down = 0, span - 1 do
      local across = span - down
      local a, b = offset[down], offset[span] + down
      local c, d = across, offset[across] + span
      for plane = 0, planes - 1 do
        local i = plane * height
        for row = i, i + rows - 1 do
          total = total + popcount(band(data[a + row], data[b + row],
                                        data[c + row], data[d + row]))
        end
      end
    end
  end
  return total
end

local function count()
  if extent < 2 then
    return 0
  end
  local size = width * height
  local columns = ffi.new("uint32_t[?]", size)
  local row_starts = ffi.new("uint32_t[?]", height + 1)
  local trees = 0
  for y, line in ipairs(lines) do
    for column in line:gmatch("()#") do
      local x = column - 1
      columns[trees] = x
      trees = trees + 1
    end
    row_starts[y] = trees
  end
  if extent <= 16 or trees * 8 <= size then
    return count_sparse(columns, row_starts)
  end
  return count_packed(columns, row_starts)
end

io.write(string.format("%.0f\n", count()))
