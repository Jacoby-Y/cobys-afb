-- Starter house: a 32 x 34 one-storey cabin built only from library pieces.
-- Paste into the Studio command bar (needs ServerStorage.AssetLibrary with its Place module).
-- Change ORIGIN to move it. Then edit, extend or take it apart: every piece is a plain library Model.
--
-- Plan (top view, front = -Z = street side, base y = 0, walls 15.2 tall):
--   x 0..32, z 0..34 (wall lines). Front: window 6, front door, window 8.
--   Back: patio slider, window 6. Each side: one window 6. Gable roof, ridge along X.
local ORIGIN = Vector3.new(0, 0, 0)

local Lib = require(game.ServerStorage.AssetLibrary.Place)
local house = Instance.new("Model")
house.Name = "StarterHouse"
Lib.parent = house

local function size(name)
	return Lib.find(name):GetExtentsSize()
end

-- Walls: {name, centre along the wall, opening unit or nil}. Pieces run wall line to wall line.
local function wallRun(pieces, place)
	for _, p in pieces do
		local w = place(p[1], p[2])
		if p[3] then
			Lib.fill(w, p[3])
		end
	end
end
-- front (z = 0, siding to -Z)
wallRun({ { "ExtWallWin6G", 4, "WindowDH6" }, { "ExtWallFrontDoorG", 14, "DoorFront7" }, { "ExtWallWin8G", 26, "WindowDH8" } },
	function(n, x) return Lib.place(n, x, 0, 0) end)
-- back (z = 34, siding to +Z)
wallRun({ { "ExtWallSliderG", 8, "DoorSlider12" }, { "ExtWallWin6G", 20, "WindowDH6" }, { "ExtWall8G", 28 } },
	function(n, x) return Lib.place(n, x, 34, 180) end)
-- left (x = 0, siding to -X)
wallRun({ { "ExtWall2G", 1 }, { "ExtWall8G", 6 }, { "ExtWallWin6G", 14, "WindowDH6" }, { "ExtWall16G", 26 } },
	function(n, z) return Lib.place(n, 0, z, 90) end)
-- right (x = 32, siding to +X)
wallRun({ { "ExtWall16G", 8 }, { "ExtWallWin6G", 20, "WindowDH6" }, { "ExtWall8G", 28 }, { "ExtWall2G", 33 } },
	function(n, z) return Lib.place(n, 32, z, -90) end)
-- corner columns hide the wall ends (built as the front-left corner; turn for the others)
Lib.place("ExtCornerG", 0, 0, 0)
Lib.place("ExtCornerG", 32, 0, -90)
Lib.place("ExtCornerG", 32, 34, 180)
Lib.place("ExtCornerG", 0, 34, 90)

-- Floor: 8 x 8 tiles cover z 0..32; a row of 4 x 4 tiles, a hair lower, covers the last 2 up to the back wall.
for x = 4, 28, 8 do
	for z = 4, 28, 8 do
		Lib.place("FloorWood8", x, z)
	end
end
for x = 2, 30, 4 do
	Lib.place("FloorWood4", x, 32.6, 0, -0.01)
end

-- Roof: span-34 gable sections on the 15.2 wall top, ridge over z = 17, a gable end on each side wall.
Lib.place("RoofGableS34P6L16", 8, 17, 0, 15.2)
Lib.place("RoofGableS34P6L16", 24, 17, 0, 15.2)
Lib.place("RoofGableEndS34P6", -1.4, 17, 90, 15.2)
Lib.place("RoofGableEndS34P6", 33.4, 17, -90, 15.2)

-- Furniture (front faces -Z at rotation 0; 0.7 = inside face of a wall plus the baseboard).
local IN = 0.7
-- living corner: sofa on the left wall facing into the room
local sofa = size("SofaA")
Lib.place("RugRect14x10", 9, 12, 90)
Lib.place("SofaA", IN + sofa.Z / 2, 12, -90)
Lib.place("CoffeeTableA", 8, 12, 90)
Lib.place("TVConsoleA", 15, 12, 90)
Lib.place("FloorLampA", 2, 5.5)
-- bedroom corner: bed against the back wall, facing the front
local bed = size("BedQueenA")
Lib.place("BedQueenA", 6, 34 - IN - bed.Z / 2, 0)
-- dining in the middle-right
Lib.place("DiningTableA", 22, 12, 90)
local chair = size("DiningChairA")
local tbl = size("DiningTableA")
Lib.place("DiningChairA", 22 - tbl.Z / 2 - chair.Z / 2 + 0.6, 12, -90)
Lib.place("DiningChairA", 22 + tbl.Z / 2 + chair.Z / 2 - 0.6, 12, 90)
-- kitchen run on the right wall, facing into the room, from the back corner
local z = 34 - IN
for _, n in { "FridgeA", "KitchenBaseA", "RangeA", "KitchenSinkBase", "KitchenBaseA" } do
	local s = size(n)
	z -= s.X / 2
	Lib.place(n, 32 - IN - s.Z / 2, z, 90)
	z -= s.X / 2
end

Lib.parent = nil
house.WorldPivot = CFrame.new() -- the front-left wall-line corner at the base
house:PivotTo(CFrame.new(ORIGIN))
house.Parent = workspace
game:GetService("ChangeHistoryService"):SetWaypoint("Starter house")
return "StarterHouse: " .. #house:GetChildren() .. " pieces"
