-- ModuleScript: ServerStorage.AssetLibraryTools.InstallAsset (source of truth: _core/install_asset.luau)
-- require(...)(manifestJson): turns an imported generator GLB (inserted as manifest.importName in ServerStorage)
-- into one Model per asset in ServerStorage.<libraryRoot>.<Category> (AssetLibrary; MiscLibrary for misc/ families,
-- so they stay out of AssetLibrary.rbxm), replacing older versions, then deletes the import.
-- Per Model: anchored MeshParts with Material + Color from their palette swatch, WorldPivot at the bottom
-- centre with LookVector = the asset's front, attributes AssetName / Generator / LibraryVersion / BuildHash.
-- Held items (manifest "grip"): a "Grip" Attachment at the hand position, oriented like the pivot, and a
-- GripOffset attribute (the grip in pivot space).
-- Refuses to install (before changing anything) if another family already has an asset of the same name.
-- lib_common.py writes out/<gen>/<gen>.install.luau: the one-line call with the manifest, for execute_luau (Edit).
local HttpService = game:GetService("HttpService")
return function(manifestJson)
local M = HttpService:JSONDecode(manifestJson)
local SS = game:GetService("ServerStorage")
local src = SS:FindFirstChild(M.importName) or workspace:FindFirstChild(M.importName)
assert(src, "import not found: insert the uploaded model as " .. M.importName .. " first")

-- Asset names are global (Place finds assets by name): stop if another family owns one of these names.
-- Same family, other category (the asset moved): the old copy is removed below.
local existing = {} -- name -> { models }
for _, rootName in { "AssetLibrary", "MiscLibrary" } do
	local root = SS:FindFirstChild(rootName)
	if root then
		for _, cat in root:GetChildren() do
			if cat:IsA("Folder") then
				for _, m in cat:GetChildren() do
					existing[m.Name] = existing[m.Name] or {}
					table.insert(existing[m.Name], m)
				end
			end
		end
	end
end
local clashes = {}
for _, a in M.assets do
	for _, m in existing[a.name] or {} do
		local gen = m:GetAttribute("Generator")
		if gen ~= M.generator then
			table.insert(clashes, a.name .. " (already in " .. tostring(gen) .. ", " .. m:GetFullName() .. ")")
		end
	end
end
assert(#clashes == 0, "asset names used by another family, rename them: " .. table.concat(clashes, "; "))

-- part name -> {asset, info}
local want = {}
for _, a in M.assets do
	for pname, info in a.parts do
		want[pname] = { asset = a, info = info }
	end
end

-- find the MeshParts (the importer wraps each as <name>_Node > <name>)
local found, missing, extra = {}, {}, {}
for _, d in src:GetDescendants() do
	if d:IsA("MeshPart") then
		local n = d.Name
		local key = want[n] and n
			or (d.Parent and want[d.Parent.Name] and d.Parent.Name)
			or (d.Parent and want[(d.Parent.Name:gsub("_Node$", ""))] and (d.Parent.Name:gsub("_Node$", "")))
		if key then
			found[key] = d
		else
			table.insert(extra, n)
		end
	end
end
for pname in want do
	if not found[pname] then
		table.insert(missing, pname)
	end
end

-- Blender (x, y, z) -> Roblox expected offset (x, z, -y). Solve yaw + scale from the two parts that are furthest apart.
local function toRbx(c)
	return Vector3.new(c[1], c[3], -c[2])
end
local names = {}
for pname in found do
	table.insert(names, pname)
end
local yaw, scale = 0, 1
local function furthest(measure)
	local bestA, bestB, bestD = nil, nil, -1
	for i = 1, #names do
		for j = i + 1, #names do
			local d = measure(toRbx(want[names[j]].info.center) - toRbx(want[names[i]].info.center))
			if d > bestD then
				bestA, bestB, bestD = names[i], names[j], d
			end
		end
	end
	return bestA, bestB, bestD
end
if #names >= 2 then
	-- scale from the 3D distance (rotation does not change it)
	local sA, sB, sD = furthest(function(e)
		return e.Magnitude
	end)
	if sD > 0.2 then
		scale = (found[sB].Position - found[sA].Position).Magnitude / sD
		if math.abs(scale - 1) > 0.01 then
			src:ScaleTo(src:GetScale() / scale)
		end
	end
end
if #names >= 1 then
	-- yaw: meshes are baked with an identity transform, so a part's own orientation is the importer's turn.
	-- Turn so every part ends at orientation 180: there the mesh space is Blender (x, z, -y) (checked on NightstandA).
	local p0 = found[names[1]]
	local _, ry, _ = p0.CFrame:ToEulerAnglesYXZ()
	yaw = math.pi - ry
	local origin = p0.Position
	src:PivotTo(CFrame.new(origin) * CFrame.Angles(0, yaw, 0) * CFrame.new(-origin) * src:GetPivot())
	-- verify against the layout when the parts spread sideways enough to read a direction
	local bestA, bestB, bestD = furthest(function(e)
		return Vector2.new(e.X, e.Z).Magnitude
	end)
	if bestD and bestD > 0.3 then
		local e = toRbx(want[bestB].info.center) - toRbx(want[bestA].info.center)
		local act = found[bestB].Position - found[bestA].Position
		local err = (Vector2.new(act.X, act.Z) - Vector2.new(e.X, e.Z)).Magnitude
		assert(err < 0.05 * bestD + 0.05, "orientation check failed (mirrored or wrong axis?), error " .. err)
	end
end

-- library folders
local libName = M.libraryRoot or "AssetLibrary"
local lib = SS:FindFirstChild(libName) or Instance.new("Folder")
lib.Name = libName
lib.Parent = SS

-- where a Blender layout position ends up in the world: offset from a found part of the same asset
local function worldOf(a, pos)
	for pname, info in a.parts do
		local p = found[pname]
		if p then
			return p.Position + (toRbx(pos) - toRbx(info.center))
		end
	end
	return nil
end

local report = { installed = {}, missing = missing, extra = extra, yawDeg = math.deg(yaw), scale = scale }
for _, a in M.assets do
	local cat = lib:FindFirstChild(a.category) or Instance.new("Folder")
	cat.Name = a.category
	cat.Parent = lib
	for _, old in existing[a.name] or {} do
		old:Destroy() -- same family (checked above): older version, possibly in another category
	end
	-- grip position, read before the parts move
	local gripWorld = a.grip and worldOf(a, a.grip)
	local model = Instance.new("Model")
	model.Name = a.name
	for pname, info in a.parts do
		local p = found[pname]
		if p then
			p.Name = pname
			p.Anchored = true
			p.Color = Color3.fromHex(info.color)
			p.Material = Enum.Material[info.material]
			p.Transparency = info.transparency or 0
			p.Reflectance = info.reflectance or 0
			p.CastShadow = (info.transparency or 0) < 0.5
			p:SetAttribute("Swatch", info.swatch)
			pcall(function()
				p.CollisionFidelity = Enum.CollisionFidelity[a.collision or "Box"]
			end)
			if info.collide == false then
				p.CanCollide = false
				p.CanQuery = false
				p.CanTouch = false
			end
			if info.doubleSided ~= nil then
				pcall(function()
					p.DoubleSided = info.doubleSided
				end)
			end
			p.Parent = model
		end
	end
	if #model:GetChildren() == 0 then
		model:Destroy()
		continue
	end
	-- world AABB -> pivot at the bottom centre, front = Blender -Y = Roblox +Z
	model.WorldPivot = CFrame.new()
	local cf, size = model:GetBoundingBox()
	local bottom = cf.Position - Vector3.new(0, size.Y / 2, 0)
	if a.pivot == "wall" then
		-- wall-mounted: centre of the back face (back = Blender +Y = Roblox -Z)
		bottom = cf.Position - Vector3.new(0, 0, size.Z / 2)
	end
	model.WorldPivot = CFrame.lookAt(bottom, bottom + Vector3.new(0, 0, 1))
	if gripWorld then
		-- Attachment on the part nearest the grip (an Attachment needs a part); same orientation as the pivot
		local best, bestD = nil, math.huge
		for _, p in model:GetChildren() do
			local d = (p.Position - gripWorld).Magnitude
			if d < bestD then
				best, bestD = p, d
			end
		end
		local att = Instance.new("Attachment")
		att.Name = "Grip"
		att.Parent = best
		att.WorldCFrame = model.WorldPivot.Rotation + gripWorld
		model:SetAttribute("GripOffset", model.WorldPivot:PointToObjectSpace(gripWorld))
	end
	if a.light and a.light.part and model:FindFirstChild(a.light.part) then
		local part = model[a.light.part]
		local att = Instance.new("Attachment")
		att.Name = "LampLight"
		att.Parent = part
		local l = Instance.new(a.light.kind)
		l.Brightness = a.light.brightness
		l.Range = a.light.range
		l.Color = Color3.fromHex(a.light.color)
		l.Shadows = a.light.shadows
		l.Parent = att
	end
	model:SetAttribute("AssetName", a.name)
	model:SetAttribute("Generator", M.generator)
	model:SetAttribute("LibraryVersion", M.libraryVersion)
	if M.buildHash then
		model:SetAttribute("BuildHash", M.buildHash)
	end
	model:PivotTo(CFrame.new(0, 0, 0))
	model.Parent = cat
	table.insert(report.installed, a.category .. "/" .. a.name .. " (" .. #model:GetChildren() .. " parts, "
		.. string.format("%.2f x %.2f x %.2f", size.X, size.Y, size.Z) .. ")")
end
src:Destroy()
game:GetService("ChangeHistoryService"):SetWaypoint("Install asset library: " .. M.generator)
return HttpService:JSONEncode(report)
end
