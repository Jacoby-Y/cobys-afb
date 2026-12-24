local tools = game.ServerStorage.AssetLibraryTools
local f = tools:FindFirstChild("_Pending_gen_yacht_fittings")
if not f then f = Instance.new("Folder"); f.Name = "_Pending_gen_yacht_fittings"; f.Parent = tools end
local v = Instance.new("StringValue"); v.Name = "003"; v.Value = [==[8833008,1.3900001049041748],"tris":384,"collide":true,"doubleSided":false,"reflectance":0.12},"YachtBatteryBank_c_red":{"swatch":"c_red","color":"B04A3E","material":"SmoothPlastic","transparency":0,"center":[34.13529968261719,34.14079666137695,1.7600001096725464],"tris":1264,"collide":true,"doubleSided":false,"reflectance":0},"YachtBatteryBank_paint_w":{"swatch":"paint_w","color":"F1EEE7","material":"SmoothPlastic","transparency":0,"center":[34.30030059814453,35.08074188232422,1.9500000476837158],"tris":132,"collide":true,"doubleSided":false,"reflectance":0}},"notes":""}],"buildHash":"43024b63aab1"}]==]; v.Parent = f
local parts = f:GetChildren()
table.sort(parts, function(a, b) return a.Name < b.Name end)
assert(#parts == 3, "missing parts: " .. #parts .. "/3")
local s = {}
for _, p in parts do table.insert(s, p.Value) end
f:Destroy()
return require(tools.InstallAsset:Clone())(table.concat(s))
