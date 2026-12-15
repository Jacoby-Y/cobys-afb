local tools = game.ServerStorage.AssetLibraryTools
local f = tools:FindFirstChild("_Pending_kit_walls")
if not f then f = Instance.new("Folder"); f.Name = "_Pending_kit_walls"; f.Parent = tools end
local v = Instance.new("StringValue"); v.Name = "004"; v.Value = [==[lide":false,"doubleSided":false,"reflectance":0},"ExtWallWin6CounterG_siding_sh":{"swatch":"siding_sh","color":"7F8C79","material":"SmoothPlastic","transparency":0,"center":[764.739990234375,-0.42100000381469727,7.932499885559082],"tris":288,"collide":false,"doubleSided":false,"reflectance":0},"ExtWallWin6CounterG_trim":{"swatch":"trim","color":"F7F7F4","material":"SmoothPlastic","transparency":0,"center":[764.739990234375,0.0,0.4000000059604645],"tris":36,"collide":false,"doubleSided":false,"reflectance":0}},"notes":"Exterior wall 8 long with a centred over-counter window opening 6 wide x 5.6 tall: sill 4.4, head 10.0 above the wall base (ground storey, 15.2 tall). The sill is 0.6 above the 3.6 kitchen counter (3.8 above the wall base). Fill with WindowOverCounter6 at the wall line, z 4.4. Siding, shadow strips and trims are non-colliding; the core and inside skin collide."}]}]==]; v.Parent = f
local parts = f:GetChildren()
table.sort(parts, function(a, b) return a.Name < b.Name end)
assert(#parts == 4, "missing parts: " .. #parts .. "/4")
local s = {}
for _, p in parts do table.insert(s, p.Value) end
f:Destroy()
return require(tools.InstallAsset:Clone())(table.concat(s))
