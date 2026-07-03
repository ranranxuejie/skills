#!/usr/bin/env python
"""会议室空闲查询与推荐脚本"""

import json
import hashlib
import requests
from datetime import datetime, date
import sys

ROOMS = {
    14: 'A436', 12: 'A417', 16: 'A211', 17: 'A200',
    19: 'A327', 20: 'A315', 22: 'A566', 23: 'A554',
    25: 'A642', 26: '662', 27: '517', 28: '618',
    29: '103报告厅', 31: '605', 32: '444', 34: '329', 35: '419'
}

PREFERRED_ROOMS = [20, 28]
BACKUP_ROOMS = [16, 17, 19, 22, 26, 23, 31]


def md5_encrypt(text):
    return hashlib.md5(text.encode()).hexdigest()


def login(session, username, password):
    md5_pwd = md5_encrypt(password)
    url = "http://10.60.104.116:8080/MRBS/base/login.action"
    resp = session.post(url, data={"userName": username, "password": md5_pwd})
    # 响应是JS对象格式 {success:true, msg:''}，需要转换为JSON
    text = resp.text.strip('"').replace("'", '"')
    text = text.replace('{success:', '{"success":').replace(', msg:', ', "msg":')
    return json.loads(text).get("success", False)


def get_meetings(session, date_str):
    url = "http://10.60.104.116:8080/MRBS/cr/listMeeting.action"
    params = {
        "meetingRoomGroupId": 1,
        "auditStatus": -1,
        "startDate": date_str,
        "endDate": date_str
    }
    resp = session.get(url, params=params)
    return resp.json()


def parse_time(s):
    return datetime.strptime(s, '%Y-%m-%d %H:%M:%S')


def get_free_slots(meetings, room_id, today, current_time):
    room_meetings = sorted([m for m in meetings if m['cid'] == room_id], key=lambda x: x['start'])
    ws = parse_time(f'{today} {current_time}:00')
    we = parse_time(f'{today} 21:30:00')
    free_slots = []
    current = ws
    for m in room_meetings:
        m_start = parse_time(m['start'])
        m_end = parse_time(m['end'])
        if m_end <= current:
            continue
        if m_start < current and m_end > current:
            current = m_end
            continue
        if m_start > current:
            free_slots.append((current, m_start))
        if m_end > current:
            current = m_end
    if current < we:
        free_slots.append((current, we))
    return free_slots


def format_slot(start, end):
    hours = (end - start).seconds / 3600
    return f'{start.strftime("%H:%M")}-{end.strftime("%H:%M")}({hours:.1f}h)'


def query(date_str=None):
    session = requests.Session()
    if not login(session, "08042", "08042"):
        return "登录失败"

    if not date_str:
        date_str = str(date.today())

    meetings = get_meetings(session, date_str)
    current_time = datetime.now().strftime('%H:%M')

    lines = []
    lines.append(f'=== {date_str} 会议室空闲查询 (当前时间: {current_time}) ===')

    now = parse_time(f'{date_str} {current_time}:00')
    end_of_day = parse_time(f'{date_str} 21:30:00')

    def format_room(slots):
        if len(slots) == 1 and slots[0][0] == now and slots[0][1] == end_of_day:
            return '**全天**'
        return " | ".join(format_slot(s, e) for s, e in slots)

    # 首选会议室
    preferred_free = []
    for room_id in PREFERRED_ROOMS:
        slots = get_free_slots(meetings, room_id, date_str, current_time)
        if slots:
            preferred_free.append((room_id, slots))

    lines.append('')
    lines.append('【首选会议室】')
    if preferred_free:
        for room_id, slots in preferred_free:
            lines.append(f'  {ROOMS[room_id]}: {format_room(slots)}')
        best = max(preferred_free, key=lambda x: sum((e-s).seconds for s, e in x[1]))
        lines.append(f'  >>> 推荐: {ROOMS[best[0]]}')
    else:
        lines.append('  A315、618 当前时段均已预约')

    # 备选会议室
    lines.append('')
    lines.append('【备选会议室】')
    backup_info = []
    for room_id in BACKUP_ROOMS:
        slots = get_free_slots(meetings, room_id, date_str, current_time)
        total_free = sum((e-s).seconds for s, e in slots)
        if slots:
            backup_info.append((room_id, slots, total_free))

    backup_info.sort(key=lambda x: -x[2])
    for room_id, slots, total in backup_info:
        lines.append(f'  {ROOMS[room_id]}: {format_room(slots)}')

    if not backup_info:
        lines.append('  所有备选会议室当前时段均已预约')

    return '\n'.join(lines)


if __name__ == '__main__':
    date_arg = sys.argv[1] if len(sys.argv) > 1 else None
    print(query(date_arg))
