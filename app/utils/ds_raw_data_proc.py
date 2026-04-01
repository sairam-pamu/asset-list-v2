# app/utils/ds_raw_data_proc.py

class DsRawDataProc:
    SOC_OSD_SETTINGS_EXPORT = 0

    SOC_SETTING_OSD_ITEMS = [
        56, 64, 66, 68, 70, 74, 76, 78,
        80, 88, 92, 94, 96, 104,
        134, 140, 160, 162,
        178, 184, 186, 188,
        190, 204,
    ]

    @staticmethod
    def soc_osd_setting_cmd_arr(mode: int):
        if mode == DsRawDataProc.SOC_OSD_SETTINGS_EXPORT:
            return DsRawDataProc.SOC_SETTING_OSD_ITEMS
        return False

    @staticmethod
    def convert_raw_to_osd(raw_json: dict, export_mode: int):
        """
        Convert realtime last_raw JSON to OSD JSON.
        Mirrors: DsRawDataProc::convertRawJson2OsdJson
        """
        cmd_arr = DsRawDataProc.soc_osd_setting_cmd_arr(export_mode)
        if not isinstance(cmd_arr, list):
            return False

        out = {}
        for key, val in (raw_json or {}).items():
            try:
                cmd = int(key.rstrip("H"), 16)
            except Exception:
                continue

            if cmd not in cmd_arr:
                continue

            data = val.get("data")
            if isinstance(data, dict):
                out[key] = data

        return out