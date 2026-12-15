-- ModuleScript: ServerStorage.AssetLibrary.Place (source of truth: _core/place_asset.luau)
-- Clone library assets by name and put them in place, without looking up categories or offsets.
--
--   local Lib = require(game.ServerStorage.AssetLibrary.Place)
--   local w = Lib.place("ExtWallWin6G", 4, 0)   -- wall centred at x=4, z=0 (its wall line), siding to -Z
--   Lib.fill(w, "WindowDH6")                    -- window unit in that wall's opening
--   Lib.place("SofaA", 10, 6, 90)               -- turned 90 degrees
--   Lib.place("BedQueenA", 4, 8, 0, 16.2)       -- base 16.2 studs up
--   Lib.list("wall")                            -- names containing "wall"
--
-- Every asset's pivot is its bottom centre; at rotation 0 its front faces -Z (the pivot's LookVector).
-- Kit walls: front = exterior (siding) side, pivot = wall line at the base. Sizes and pairings: kit/KIT_SPEC.md.
-- Runs from the command bar or a server script (the library lives in ServerStorage).
-- Also finds misc models (weapons, cars) installed in ServerStorage.MiscLibrary.
local lib = script.Parent

-- grid: snap x/z to this many studs (nil = no snapping). parent: where clones go (nil = workspace).
local Lib = { grid = nil, parent = nil }

-- Opening units: pivot offset from the opening's bottom centre, and the sill height above the wall base.
-- From kit/KIT_SPEC.md, "Placing in Studio". First matching prefix wins.
local OPENINGS = {
	-- post office kit (kit_post): PostDoorVestibule needs no entry (no offset, sill 0)
	{ "PostWindow", Vector3.new(0, 0.62, 0.02), 3.4 },
	{ "PostDoorEntry", Vector3.new(0, 0, 0.17), 0 },
	{ "PostDoorStorefront", Vector3.new(0, 0, 0.03), 0 },
	{ "PostDoorWorkroom", Vector3.new(0, 0, 0.02), 0 },
	{ "PostCounterGrille", Vector3.new(0, 0, -0.43), 0 },
	{ "PostLookoutStrip", Vector3.new(0, 0.30, 0.09), 12 },
	{ "WindowOverCounter", Vector3.new(0, 0.70, 0), 4.4 },
	{ "WindowFixed5x4", Vector3.new(0, 0.70, 0), 4.4 },
	{ "Window", Vector3.new(0, 0.70, 0), 3.0 },
	{ "Shutters", Vector3.new(0, -0.10, 0.59), 3.0 },
	{ "DoorInterior", Vector3.new(0, 0, 0.04), 0 },
	{ "DoorFront", Vector3.new(0, 0, 0.14), 0 },
	{ "DoorExterior", Vector3.new(0, 0, 0.07), 0 },
	{ "Door", Vector3.zero, 0 },
}

local index
local function buildIndex()
	if not index then
		index = {}
		local roots = { lib, lib.Parent and lib.Parent:FindFirstChild("MiscLibrary") }
		for _, root in roots do
			for _, cat in root:GetChildren() do
				if cat:IsA("Folder") then
					for _, m in cat:GetChildren() do
						if index[m.Name] then
							warn(`Place: two assets named {m.Name} ({index[m.Name]:GetFullName()}, {m:GetFullName()}); using the first`)
						else
							index[m.Name] = m
						end
					end
				end
			end
		end
	end
	return index
end

local function find(name)
	return buildIndex()[name] or error("no asset named " .. tostring(name) .. " (try Lib.list)", 3)
end

local function snap(v)
	local g = Lib.grid
	return (g and g > 0) and math.round(v / g) * g or v
end

-- Clone `name` with its pivot at (x, y, z), turned rot degrees about Y (snapped to 90). Returns the clone.
function Lib.place(name, x, z, rot, y, parent)
	local m = find(name):Clone()
	local turn = math.round((rot or 0) / 90) * 90
	m:PivotTo(CFrame.new(snap(x or 0), y or 0, snap(z or 0)) * CFrame.Angles(0, math.rad(turn), 0))
	m.Parent = parent or Lib.parent or workspace
	return m
end

-- Put a window, door or shutter unit into the centred opening of `wall` (a placed wall Model).
-- sill: height of the opening bottom above the wall base (default: 3 for windows, 0 for doors).
function Lib.fill(wall, unitName, sill)
	local offset, defaultSill = Vector3.zero, 0
	for _, o in OPENINGS do
		if unitName:sub(1, #o[1]) == o[1] then
			offset, defaultSill = o[2], o[3]
			break
		end
	end
	local m = find(unitName):Clone()
	m:PivotTo(wall:GetPivot() * CFrame.new(0, sill or defaultSill, 0) * CFrame.new(-offset))
	m.Parent = wall.Parent
	return m
end

function Lib.find(name)
	return find(name)
end

-- Sorted names containing `pattern` (plain text, case ignored); all names when nil.
function Lib.list(pattern)
	local out = {}
	for n in buildIndex() do
		if not pattern or n:lower():find(pattern:lower(), 1, true) then
			table.insert(out, n)
		end
	end
	table.sort(out)
	return out
end

-- Forget the name index (after installing more families).
function Lib.refresh()
	index = nil
end

return Lib
