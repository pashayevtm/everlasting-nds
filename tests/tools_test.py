#!/usr/bin/env python3
"""Тесты инструментов правки готового ROM: rom_tool (NitroFS) и script_edit (тексты). Используется синтетический ROM."""
import os, random, struct, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, '..'); T = os.path.join(root, 'tools')
sys.path.insert(0, T)
import rom_tool, script_edit
fails = 0
def check(c, m):
    global fails; fails += not c; print(('ok  ' if c else 'FAIL'), m)

def make_rom(files):
    """Минимальный NDS: заголовок, ARM9/ARM7 (случайные байты), NitroFS с корневыми файлами и папкой snd/."""
    random.seed(1); arm9 = bytes(random.randrange(256) for _ in range(1000)); arm7 = bytes(random.randrange(256) for _ in range(500))
    names = list(files); sub = ['music.bin']
    root_entries = b''.join(bytes([len(n)]) + n.encode() for n in names) + bytes([0x80 | 3]) + b'snd' + struct.pack('<H', 0xF001) + b'\0'
    sub_entries = b''.join(bytes([len(n)]) + n.encode() for n in sub) + b'\0'
    fnt = struct.pack('<IHH', 16, 0, 2) + struct.pack('<IHH', 16 + len(root_entries), len(names), 0xF000) + root_entries + sub_entries
    allfiles = [files[n] for n in names] + [b'MUSIC']
    d = bytearray(0x4000); d[0:12] = b'TEST\0\0\0\0\0\0\0\0'
    p = 0x4000; d += arm9; struct.pack_into('<4I', d, 0x20, 0x4000, 0x2000800, 0x2000000, len(arm9))
    p7 = (len(d) + 0x1FF) & ~0x1FF; d += b'\0' * (p7 - len(d)); d += arm7; struct.pack_into('<4I', d, 0x30, p7, 0x2380000, 0x2380000, len(arm7))
    pf = (len(d) + 0x1FF) & ~0x1FF; d += b'\0' * (pf - len(d)); fnt_off = len(d); d += fnt
    pa = (len(d) + 0x1FF) & ~0x1FF; d += b'\0' * (pa - len(d)); fat_off = len(d); d += b'\0' * (8 * len(allfiles))
    for i, f in enumerate(allfiles):
        s = (len(d) + 0x1FF) & ~0x1FF; d += b'\0' * (s - len(d)); d += f; struct.pack_into('<2I', d, fat_off + 8 * i, s, s + len(f))
    struct.pack_into('<4I', d, 0x40, fnt_off, len(fnt), fat_off, 8 * len(allfiles))
    struct.pack_into('<I', d, 0x80, len(d)); d[0x14] = 0
    struct.pack_into('<H', d, 0x15E, rom_tool.crc16(bytes(d[:0x15E])))
    return bytes(d), arm9, arm7

orig = {'script.bin': b'S' * 300, 'assets.bin': b'A' * 700, 'font.bin': b'F' * 100}
rom, arm9, arm7 = make_rom(orig)
r = rom_tool.Rom(rom)
check(sorted(r.files) == ['assets.bin', 'font.bin', 'script.bin', 'snd/music.bin'], 'rom_tool видит корневые файлы и вложенную папку')
check(r.read('snd/music.bin') == b'MUSIC' and r.read('font.bin') == b'F' * 100, 'чтение файлов')
r.replace('font.bin', b'f' * 50)                         # меньше - на то же место
r.replace('script.bin', b'N' * 5000)                     # больше - в конец
r.replace('snd/music.bin', b'M' * 40000)
out = r.finish(); r2 = rom_tool.Rom(out)
check(r2.read('font.bin') == b'f' * 50 and r2.read('script.bin') == b'N' * 5000 and r2.read('snd/music.bin') == b'M' * 40000, 'замена: на месте и с дописыванием в конец')
check(r2.read('assets.bin') == b'A' * 700, 'нетронутые файлы остались')
check(out[0x4000:0x4000 + 1000] == arm9 and struct.unpack('<I', out[0x20:0x24])[0] == 0x4000, 'ARM9 не изменён')
p7 = struct.unpack('<I', out[0x30:0x34])[0]; check(out[p7:p7 + 500] == arm7, 'ARM7 не изменён')
check(struct.unpack('<H', out[0x15E:0x160])[0] == rom_tool.crc16(out[:0x15E]) and struct.unpack('<I', out[0x80:0x84])[0] == len(out), 'размер и CRC заголовка пересчитаны')
check((0x20000 << out[0x14]) >= len(out), 'ёмкость в заголовке покрывает размер')
# повторные правки не раздувают ROM, если файл не больше
r3 = rom_tool.Rom(out); r3.replace('script.bin', b'Q' * 4000); out2 = r3.finish()
check(len(out2) == len(out) and rom_tool.Rom(out2).read('script.bin') == b'Q' * 4000, 'повторная замена на меньший файл не увеличивает ROM')

# script_edit: правка строки без изменения кода
tmp = tempfile.mkdtemp(); sb = os.path.join(tmp, 's.bin')
subprocess.check_call([sys.executable, os.path.join(T, 'rpy2bin.py'), sb, os.path.join(root, 'tests', 'realistic.rpy')], stdout=subprocess.DEVNULL)
b = open(sb, 'rb').read(); _, stroff, code_off, _, strs = script_edit.parse(b)
check(script_edit.build(b, strs) == b, 'script_edit: пересборка без правок даёт тот же файл')
i = next(k for k, s in enumerate(strs) if s.startswith('Добро пожаловать'))
tsv = os.path.join(tmp, 'e.tsv'); open(tsv, 'w', encoding='utf-8').write(f'{i}\tДобро пожаловать в НОВЫЙ лагерь!\\nВторая строка\n')
nb = os.path.join(tmp, 'n.bin'); subprocess.check_call([sys.executable, os.path.join(T, 'script_edit.py'), 'import', sb, tsv, nb], stdout=subprocess.DEVNULL)
nb_bytes = open(nb, 'rb').read(); _, nstroff, _, _, nstrs = script_edit.parse(nb_bytes)
check(nstrs[i] == 'Добро пожаловать в НОВЫЙ лагерь!\nВторая строка' and nb_bytes[20:stroff] == b[20:stroff], 'script_edit: текст изменён, код побайтно прежний')
# и в игре: прогнать через VM
subprocess.check_call(['gcc', '-o', os.path.join(tmp, 'ht'), os.path.join(here, 'host_test.c'), os.path.join(root, 'engine/game.c'), os.path.join(root, 'engine/vm.c'), os.path.join(root, 'engine/gfx.c'), '-I' + os.path.join(root, 'engine')], stderr=subprocess.DEVNULL)
o = subprocess.run([os.path.join(tmp, 'ht'), nb, '0,0'], capture_output=True, text=True).stdout
check('НОВЫЙ лагерь' in o and 'Вторая строка' in o, 'игра показывает изменённый текст')
# ndsonly: убрать DSi-признак
fr2, _, _ = make_rom({'script.bin': b'S' * 10}); fr2 = bytearray(fr2); fr2[0x12] = 2
for i in range(0x180, 0x200): fr2[i] = 0x55
fr2[0x15E:0x160] = struct.pack('<H', rom_tool.crc16(bytes(fr2[:0x15E])))
rr = rom_tool.Rom(bytes(fr2)); rr.nds_only(); o2 = rr.finish()
check(o2[0x12] == 0 and not any(o2[0x180:0x1000]) and struct.unpack('<H', o2[0x15E:0x160])[0] == rom_tool.crc16(o2[:0x15E]) and rom_tool.Rom(o2).read('script.bin') == b'S' * 10, 'ndsonly: unitcode=0, DSi-поля очищены, CRC пересчитан, файлы целы')
# update_rom: всё содержимое одной командой
base = os.path.join(tmp, 'base.nds'); fr, _, _ = make_rom({'script.bin': b'S' * 100, 'assets.bin': b'A' * 100, 'font.bin': b'F' * 100, 'config.bin': b'c' * 10, 'audio.bin': b'a' * 10}); open(base, 'wb').write(fr)
cfg = os.path.join(tmp, 'c.cfg'); open(cfg, 'w').write('title=Тест\naudio=1\n')
upd = os.path.join(tmp, 'u.nds')
subprocess.check_call([sys.executable, os.path.join(T, 'update_rom.py'), base, upd, '--rpy', os.path.join(root, 'tests', 'realistic.rpy'), '--assets', os.path.join(root, 'data', 'assets_sample'), '--audio', os.path.join(root, 'data', 'audio.tsv'), '--config', cfg], stdout=subprocess.DEVNULL)
ru = rom_tool.Rom(open(upd, 'rb').read())
check(ru.read('script.bin')[:4] == b'ESN2' and ru.read('assets.bin')[:4] == b'ESA2' and ru.read('audio.bin')[:4] == b'ESS1' and ru.read('config.bin') == b'title=\xd0\xa2\xd0\xb5\xd1\x81\xd1\x82\naudio=1\n' and ru.read('font.bin') == b'F' * 100, 'update_rom: сценарий, ресурсы, звук и настройки заменены, шрифт не тронут')
# дизассемблер, аудит, охват
out = subprocess.run([sys.executable, os.path.join(T, 'script_dump.py'), sb], capture_output=True, text=True).stdout
check('label start:' in out and 'SAY #0 Славя:' in out and 'MENU (2 вариантов)' in out and '(если ' in out, 'script_dump: метки, реплики, меню и условия читаются обратно')
au = subprocess.run([sys.executable, os.path.join(T, 'audit_rom.py'), upd], capture_output=True, text=True).stdout
check('реплик 13' in au and 'bg      нужно уникальных:' in au, 'audit_rom: статистика и список нужных ресурсов')
cv = subprocess.run([sys.executable, os.path.join(T, 'coverage.py'), sb, '100'], capture_output=True, text=True).stdout
check('ENDED 100' in cv and 'Охват:' in cv, 'coverage: случайные прохождения заканчиваются без зацикливания')
print('ВСЁ ОК' if not fails else f'ПРОВАЛЕНО {fails}'); sys.exit(1 if fails else 0)
