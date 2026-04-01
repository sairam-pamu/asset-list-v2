from typing import Dict

class BaseRespCodes:
    PROC_FAIL = 0x00
    PROC_OK = 0x01
    PROC_INVALID = 0x10
    PROC_NO_ACCESS = 0x11
    PROC_DATA_FULL = 0x12
    PROC_INVALID_USER = 0x13
    PROC_INVALID_PW = 0x14
    PROC_NOT_EXISTED = 0x15
    PROC_BLOCKED = 0x16
    PROC_UNINITIALIZED = 0x17
    PROC_TOKEN_ERROR = 0x18
    PROC_MEM_VIEW_ERROR = 0x19
    PROC_FILE_INVALID = 0x1A
    PROC_WAITING = 0x1B
    PROC_EXCEEDED_ATTEMPT = 0x1C
    PROC_FOREIGN_KEY_CONSTRAINT = 0xFC
    PROC_SERIALIZATION_FAILURE = 0xFD
    PROC_DUPLICATE = 0xFE
    PROC_SQL_ERROR = 0xFF

    PROC_TXT: Dict[int, str] = {
        PROC_FAIL: 'fail',
        PROC_OK: 'ok',
        PROC_INVALID: 'invalid input',
        PROC_NO_ACCESS: 'permission denied',
        PROC_DATA_FULL: 'data full',
        PROC_INVALID_USER: 'invalid ID',
        PROC_INVALID_PW: 'invalid password',
        PROC_NOT_EXISTED: 'not existed',
        PROC_BLOCKED: 'blocked',
        PROC_UNINITIALIZED: 'uninitialized',
        PROC_TOKEN_ERROR: 'token error',
        PROC_MEM_VIEW_ERROR: 'user view error',
        PROC_FILE_INVALID: 'file invalid',
        PROC_WAITING: 'process waiting',
        PROC_EXCEEDED_ATTEMPT: "You've exceeded the maximum number of attempts",
        PROC_FOREIGN_KEY_CONSTRAINT: 'data with key constraint',
        PROC_SERIALIZATION_FAILURE: 'data serialization failure',
        PROC_DUPLICATE: 'data duplicate',
        PROC_SQL_ERROR: 'server internal error',
    }

class DisplayNetwork:
    DETECT_THRESHOLD = 2

class DisplayAlarm:
    DISPLAY_ALARM_FILTER_MAP = {
        '101': 'a_fan_1',
        '102': 'a_overheat',
        '103': 'a_nosignal',
        '104': 'a_time_confused',
        '105': 'a_powerstate',
        '106': 'a_bright_h',
        '107': 'a_failover',
        '108': 'a_lcm_stick',
        '109': 's_door',
        '110': 's_lightbox',
        '111': 'a_pw_supply',
        '112': 'a_lan_switch_pw',
        '113': 'a_lcm_pw',
        '114': 'a_player_pw',
        '115': 'a_thermal',
        '116': 'a_flood',
        '117': 'a_fan',
        '201': 'condition_flg',
        '202': 'a_sn_changed',
        '203': 's_reboot',
        '204': 'a_lcm_mount',
        '205': 'a_kiosk_mcb',
        '206': 'a_company',
        '207': 'a_freq',
    }

CONDITION_ALLOWED = {-1, 0, 1, 2, 3, 1000}
MODE_ALLOWED = {0, 1, 2, 3}
MAX_PER_PAGE = 200
