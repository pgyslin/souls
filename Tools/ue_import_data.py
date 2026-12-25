"""Imports Data/DT_*.csv into Data Tables."""
import unreal, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
T = unreal.AssetToolsHelpers.get_asset_tools(); L = unreal.EditorAssetLibrary
for name, row in dict(Attacks="Attack", Locos="Loco", Classes="Class", Enemies="Enemy", Difficulties="Difficulty", Npcs="Npc", Quests="Quest").items():
    path = f"/Game/Data/DT_{name}"
    dt = L.load_asset(path) if L.does_asset_exist(path) else None
    if not dt:
        f = unreal.DataTableFactory(); f.set_editor_property("struct", unreal.load_object(None, f"/Script/Suture.Suture{row}Row"))
        dt = T.create_asset(f"DT_{name}", "/Game/Data", unreal.DataTable, f)
    ok = unreal.DataTableFunctionLibrary.fill_data_table_from_csv_file(dt, f"{ROOT}Data/DT_{name}.csv")
    L.save_asset(path, False)
    unreal.log(f"@@ {name} ok={ok} rows={len(unreal.DataTableFunctionLibrary.get_data_table_row_names(dt))}")
