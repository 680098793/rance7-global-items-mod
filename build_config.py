# -*- coding: utf-8 -*-
"""战国兰斯（Rance7）全局道具效果修改器 —— 构建脚本。

用法：
  1. 把整个文件夹放到游戏安装目录（与 Rance7.exe 同一层），或设置环境变量 RANCE7_GAME。
  2. 编辑 items_config.txt（一行一个道具编号，# 为注释）。
  3. 运行 build_config.bat（需要 Python 3.8+；Windows 10/11 自带的 py 也可以）。

支持 SUPPORTED_BASE_HASHES 里列出的 rance7.ain（旧汉化版与 2026-12 Steam 更新版，见 version.json）。
其它版本会被拒绝，绝不会覆盖。
"""
import re, sys, subprocess, os, shutil, io, hashlib, time

HERE = os.path.dirname(os.path.abspath(__file__))

SUPPORTED_BASE_HASHES = {
    "e52e8905b324cbe03e3175107f6f6bed95009761f43a94645bc792677be963e5",  # 旧汉化版 8,634,981 B
    "5bd5f175b3c6bb9b06ac7833143107e311f5abc11bc7254185563e597f4c8dc6",  # 2026-12 Steam 更新版 7,486,780 B
}

CFG = os.path.join(HERE, 'items_config.txt')
JAM = os.path.join(HERE, 'rance7.jam')
BASE = os.path.join(HERE, 'rance7.orig.ain')
OUT_AIN = os.path.join(HERE, 'rance7.cfg.ain')
ALICE = os.path.join(HERE, 'alice.exe')
jsrc = os.path.join(HERE, 'rance7.cfg.jam')
LAST = os.path.join(HERE, 'last_build.sha256')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def find_game_dir():
    cands = []
    for a in sys.argv[1:]:
        if a.startswith('--game='):
            cands.append(a.split('=', 1)[1])
    if os.environ.get('RANCE7_GAME'):
        cands.insert(0, os.environ['RANCE7_GAME'])
    cands += [os.path.dirname(HERE), HERE, os.path.dirname(os.path.dirname(HERE))]
    for c in cands:
        c = os.path.abspath(c)
        if os.path.isfile(os.path.join(c, 'Rance7.exe')) and os.path.isfile(os.path.join(c, 'rance7.ain')):
            return c
    return None


def fail(msg):
    print('\n[错误] ' + msg)
    return 1


TURN_BLOCKS = {
    # id: (数值行, 调用函数) —— 跳转标签由正则从源码动态捕获，不写死地址
    54: ('PUSH 20', '俠暫悢捛壛'),   # 人望之杖：每回合 +20 兵
    51: ('PUSH 1',  '僉儍儔岲姶搙捛壛'),  # 鬼畜照片：每回合好感 +1
    52: ('PUSH 2',  '僉儍儔岲姶搙捛壛'),  # 兰斯之爱：每回合好感 +2
    53: ('PUSH 50', '俠暫悢曗廩'),   # 专属护士：每回合补充 50 兵
}
NEED_LOCAL_AA = {'俠暫悢捛壛', '俠暫悢曗廩'}


def patch_turn_items(jam, pii, wanted):
    """把 F801 里 51/52/53/54 的“持有者一人”每回合效果改成“我方全员”。"""
    done = []
    for item in sorted(wanted):
        valine, call = TURN_BLOCKS[item]
        pat = re.compile(
            r"\tPUSHLOCALPAGE\n\tPUSH 6\n\tPUSH " + str(item) + r"\n\tITOLI\n"
            r"\tCALLFUNC 傾僀僥儉曐桳幰斣崋\n\tLI_ASSIGN\n\tPOP\n"
            r"\tSH_LOCALREF iic\n\tPUSH 0\n\tNOTE\n\tIFZ (0x[0-9a-f]+)\n"
            r".*?\n\tJUMP \1", re.S)
        m = pat.search(jam)
        if not m:
            print('WARNING: per-turn block for item %d not found' % item)
            continue
        nxt = m.group(1)
        if call in NEED_LOCAL_AA:
            pre = ("\tPUSHLOCALPAGE\n\tPUSH 3\n" + valine + "\n\tITOLI\n\tLI_ASSIGN\n\tPOP\n"
                   "\tSH_LOCALREF aa\n")
            val = ""
        else:
            pre = ""
            val = valine + "\n\tITOLI\n"
        body = (pre + val + "\tSH_LOCALREF a1\n\tPUSH 999\n\tCALLFUNC " + call + "\n\tPOP\n")
        loop = ("\tSH_LOCALASSIGN a1 0\n"
                "TURN%d_LOOP:\n" % item +
                "\tSH_LOCALREF a1\n\tPUSH 61\n\tLT\n\tIFZ " + nxt + "\n"
                "\tSH_GLOBALREF gs\n\tSH_LOCALREF ii\n\tREF\n\tSH_LOCALREF a1\n\tREF\n"
                "\tPUSH 1\n\tREF\n\tPUSH 0\n\tNOTE\n\tIFZ TURN%d_NEXT\n" % item +
                "\tSH_GLOBALREF gs\n\tSH_LOCALREF ii\n\tREF\n\tSH_LOCALREF a1\n\tREF\n"
                "\tPUSH 67\n\tREF\n\tSH_GLOBALREF " + pii + "\n\tEQUALE\n"
                "\tIFZ TURN%d_CHK2\n\tJUMP TURN%d_BODY\n" % (item, item) +
                "TURN%d_CHK2:\n" % item +
                "\tSH_GLOBALREF gs\n\tSH_LOCALREF ii\n\tREF\n\tSH_LOCALREF a1\n\tREF\n"
                "\tPUSH 11\n\tREF\n\tPUSH 0\n\tGT\n\tIFZ TURN%d_NEXT\n" % item +
                "TURN%d_BODY:\n" % item +
                body +
                "TURN%d_NEXT:\n" % item +
                "\tPUSHLOCALPAGE\n\tPUSH 1\n\tSH_LOCALREF a1\n\tPUSH 1\n\tLI_ADD\n\tITOLI\n\tLI_ASSIGN\n\tPOP\n"
                "\tJUMP TURN%d_LOOP\n" % item)
        jam = jam[:m.start()] + loop + jam[m.end():]
        done.append(item)
    if done:
        print('per-turn item loops inserted for:', done)
    return jam


def read_text(path):
    for enc in ('utf-8-sig', 'utf-8', 'gbk'):
        try:
            return open(path, encoding=enc).read()
        except UnicodeDecodeError:
            continue
    raise SystemExit('cannot decode %s (save it as UTF-8 or ANSI/GBK)' % path)


def load_ids(path):
    ids = []
    for line in read_text(path).splitlines():
        s = line.split('#', 1)[0].strip()
        if not s:
            continue
        for tok in re.split(r'[,\s]+', s):
            if tok:
                n = int(tok)
                if not (0 < n <= 90):
                    raise SystemExit('invalid item id: %d' % n)
                ids.append(n)
    return sorted(set(ids))


def main():
    os.chdir(HERE)
    if not os.path.exists(ALICE):
        return fail('找不到 alice.exe。请把 alice-tools 0.13.0 的 alice.exe 放进本目录（见 tools/README.md）。')
    game = find_game_dir()
    if not game:
        return fail('找不到游戏目录（需要同级存在 Rance7.exe 和 rance7.ain）。\n'
                    '请把本文件夹放进游戏安装目录，或设置环境变量 RANCE7_GAME，或加参数 --game=<游戏目录>。')
    target = os.path.join(game, 'rance7.ain')
    print('game dir:', game)
    cur_sha = sha256(target)
    base_sha = sha256(BASE) if os.path.exists(BASE) else None
    known = io.open(LAST, encoding='utf-8').read().strip() if os.path.exists(LAST) else None
    if base_sha is None:
        if cur_sha not in SUPPORTED_BASE_HASHES:
            return fail('本机 rance7.ain 不是受支持的版本（sha256=%s）。\n'
                        '请先把游戏还原成原版（例如 Steam 验证文件完整性），并确认版本与 version.json 一致。' % cur_sha[:16])
        shutil.copy2(target, BASE)
        base_sha = cur_sha
        print('首次运行：已把当前 rance7.ain 备份为 rance7.orig.ain')
    if base_sha not in SUPPORTED_BASE_HASHES:
        return fail('rance7.orig.ain 不是受支持的版本（sha256=%s）。' % base_sha[:16])
    if cur_sha != base_sha and cur_sha != known:
        return fail('游戏目录的 rance7.ain 既不是原版、也不是本修改器上一次的产物。\n'
                    '  当前 sha256: %s\n  原版 sha256: %s\n'
                    '可能 Steam 更新了游戏（新版不受支持），或别的程序改过它。为避免覆盖未知文件，已中止。' % (cur_sha, base_sha))
    if not os.path.exists(JAM):
        print('rance7.jam missing, dumping from rance7.orig.ain ...')
        r = subprocess.run([ALICE, 'ain', 'dump', '-c',
                            '--input-encoding', 'GB18030', '--output-encoding', 'UTF-8',
                            '-o', JAM, BASE], capture_output=True, text=True)
        if r.returncode != 0:
            print('DUMP FAILED')
            print(r.stderr[-3000:])
            return 1

    ids = load_ids(CFG)
    print('enabled items:', ids)

    jam = open(JAM, encoding='utf-8').read()

    # ---------- F930 item-check: player faction implicitly owns enabled items ----------
    m = re.search(r'(?ms)^FUNC 930\n(.*?)^ENDFUNC [^\n]*\n', jam)
    lines = m.group(0).split('\n')
    pii = None
    for l in lines:
        if 'SH_GLOBALREF' in l:
            pii = l.strip().split(' ', 1)[1]
            break
    if not pii:
        raise SystemExit('player faction token not found')
    print('player faction token:', repr(pii))

    # 插在 FUNC 第一行之前：函数入口栈是空的，命中时 RETURN 不会留下残余值
    idx = 0
    # 只有"我方阵营"才套用白名单；敌方阵营（ii != pii）直接走原版逻辑，
    # 否则敌人也会被判定为装备了配置里的道具（防御结界、伤害加成都会落到敌人身上）。
    # 注意：F991（战斗）里 ii 恒为 0（战场数组选择子），不能用 ii==pii 判阵营；
    # 改为读该武将记录的“所属势力”字段(67) 判断，战斗副本里这个字段是保留的。
    # 先挡掉特殊调用：iic==0 表示“全局持有数”查询；ii>=17 是 999 之类的伪阵营，
    # 直接去索引 gs[ii][iic] 会越界（Sys42VM 报 REF 错误）。
    ins = ['\tSH_LOCALREF iic', '\tPUSH 0', '\tEQUALE', '\tIFNZ CFG_SLOT',
           '\tSH_LOCALREF iic', '\tPUSH 38', '\tLT', '\tIFZ CFG_SLOT',
           '\tSH_LOCALREF ii', '\tPUSH 17', '\tLT', '\tIFZ CFG_SLOT',
           '\tSH_GLOBALREF gs', '\tSH_LOCALREF ii', '\tREF',
           '\tSH_LOCALREF iic', '\tREF', '\tPUSH 72', '\tREF',
           '\tPUSH 2359', '\tEQUALE', '\tIFZ CFG_SLOT']
    for it in ids:
        ins += ['\tSH_LOCALREF it', '\tPUSH %d' % it, '\tEQUALE', '\tIFNZ CFG_YES']
    ins += ['\tJUMP CFG_SLOT', 'CFG_YES:', '\tPUSH 1', '\tITOLI', '\tRETURN', 'CFG_SLOT:']
    new_block = '\n'.join(lines[:idx + 1] + ins + lines[idx + 1:])
    jam = jam[:m.start()] + new_block + jam[m.end():]

    # ---------- F1068 status: apply simple item blocks to every player character ----------
    m2 = re.search(r'(?ms)^FUNC 1068\n(.*?)^ENDFUNC [^\n]*\n', jam)
    l2 = m2.group(0).split('\n')
    out = []
    i = 0
    patched = []
    while i < len(l2):
        seg = [x.strip() for x in l2[i:i + 10]]
        if (len(seg) == 10 and seg[0] == 'SH_GLOBALREF gs' and seg[1] == 'SH_LOCALREF ii2'
                and seg[2] == 'REF' and seg[3] == 'SH_LOCALREF iic' and seg[4] == 'REF'
                and seg[5] == 'PUSH 53' and seg[6] == 'REF' and seg[8] == 'EQUALE'
                and seg[9].startswith('IFZ ')):
            mm = re.match(r'PUSH (\d+)$', seg[7])
            if mm and int(mm.group(1)) in ids:
                it = int(mm.group(1))
                out += ['\tSH_LOCALREF ii2', '\tSH_GLOBALREF ' + pii, '\tEQUALE', '\t' + seg[9]]
                # 给我方真实角色记录打上“我方”标记(72)，供 F930 的配置道具白名单识别
                out += ['\tSH_GLOBALREF gs', '\tSH_LOCALREF ii2', '\tREF',
                        '\tSH_LOCALREF iic', '\tREF', '\tPUSH 72', '\tPUSH 2359',
                        '\tITOLI', '\tLI_ASSIGN', '\tPOP']
                patched.append(it)
                i += 10
                continue
        out.append(l2[i])
        i += 1
    new2 = '\n'.join(out)
    # 技数上限 6 -> 9，否则工作徽章的 +2 会被截断
    new2 = new2.replace('\tPUSH 29\n\tREF\n\tPUSH 6\n\tGT', '\tPUSH 29\n\tREF\n\tPUSH 9\n\tGT')
    new2 = new2.replace('\tPUSH 29\n\tPUSH 6\n\tITOLI\n\tLI_ASSIGN', '\tPUSH 29\n\tPUSH 9\n\tITOLI\n\tLI_ASSIGN')
    jam = jam[:m2.start()] + new2 + jam[m2.end():]
    print('F1068 blocks patched for items:', patched)

    # ---------- 开战时按“槽位 53 == 道具号”判定的效果（黄泉时钟/守护纸大人等）----------
    # 这些效果写在 F988(战斗初期化)/F892/F916/F985 里，直接比较装备槽 53。
    # 配置版道具不在槽里，所以改成调用 アイテム確認(it, 武将, 阵营)，由 F930 白名单返回 1。
    m5 = re.search(r'(?ms)^FUNC 930\n(.*?)^ENDFUNC ([^\n]*)\n', jam)
    itemcheck = m5.group(2).strip()
    # 开战类道具（68 黄泉时钟 / 70 守护纸大人）的"全员生效"改写：
    # 会动到合战初始化/结算，默认开启；设 R7_BATTLE_ITEMS=0 可关闭。
    SKILL_FUNCS = {892, 916, 985, 988} if os.environ.get('R7_BATTLE_ITEMS','1') != '0' else set()
    jl = jam.split('\n')
    cur = None
    out5 = []
    conv = []
    i = 0
    while i < len(jl):
        mm = re.match(r'^FUNC (\d+)\s*$', jl[i])
        if mm:
            cur = int(mm.group(1))
        if (cur in SKILL_FUNCS and i + 8 < len(jl)):
            seg = [x.strip() for x in jl[i:i + 9]]
            if (seg[0] == 'SH_GLOBALREF gs' and seg[1] == 'SH_LOCALREF ii' and seg[2] == 'REF'
                    and seg[3] == 'SH_LOCALREF iic' and seg[4] == 'REF'
                    and seg[5] == 'PUSH 53' and seg[6] == 'REF' and seg[8] == 'EQUALE'):
                mi = re.match(r'PUSH (\d+)$', seg[7])
                if mi and int(mi.group(1)) in ids:
                    it = int(mi.group(1))
                    n = len(conv)
                    out5 += [
                        # cond1: 所属勢力 == 玩家阵营
                        '\tSH_GLOBALREF gs', '\tSH_LOCALREF ii', '\tREF',
                        '\tSH_LOCALREF iic', '\tREF', '\tPUSH 67', '\tREF',
                        '\tSH_GLOBALREF ' + pii, '\tEQUALE',
                        '\tIFZ CFG_B%d' % n,
                        '\tPUSH 1', '\tJUMP CFG_E%d' % n,
                        'CFG_B%d:' % n,
                        # cond2: 好感度 > 0（客将/已登用武将）
                        '\tSH_GLOBALREF gs', '\tSH_LOCALREF ii', '\tREF',
                        '\tSH_LOCALREF iic', '\tREF', '\tPUSH 11', '\tREF',
                        '\tPUSH 0', '\tGT',
                        'CFG_E%d:' % n,
                    ]
                    conv.append((cur, it))
                    i += 9
                    continue
        out5.append(jl[i])
        i += 1
    jam = '\n'.join(out5)
    print('slot53 checks converted for items:', conv)

    # 黄泉时钟(68)：原版是「装备者开战时时间+5」。全员生效会变成每个角色都+5，
    # 所以把该处 LI_PLUSA 改成 LI_ASSIGN（开战时间初始为0，等价于只加一次）。
    if 68 in ids:
        jl2 = jam.split('\n')
        flipped = False
        for i in range(len(jl2) - 12):
            if jl2[i].strip() == 'PUSH 68' and i + 7 < len(jl2) and 'CALLFUNC ' + itemcheck == jl2[i + 4].strip():
                for k in range(i + 5, min(i + 30, len(jl2))):
                    if jl2[k].strip() == 'LI_PLUSA':
                        jl2[k] = jl2[k].replace('LI_PLUSA', 'LI_ASSIGN')
                        flipped = True
                        break
                break
        if flipped:
            jam = '\n'.join(jl2)
            print('item 68 time bonus set once (LI_ASSIGN)')

    # ---------- F3764 武将一览 的自动刷新（默认开启）----------
    # 说明：直接调用 フラグ調整 会顺带跑一遍事件/国 flag 的调整，可能干扰剧情状态
    # （例如让「提升国力后才能进攻上杉」的剧情判定反复重置）。
    # 可用 R7_REFRESH=0 关闭。
    if os.environ.get('R7_REFRESH','1') != '0':
        m3 = re.search(r'(?ms)^FUNC 1067\n(.*?)^ENDFUNC ([^\n]*)\n', jam)
        flag_token = m3.group(2).strip()
        m4 = re.search(r'(?m)^FUNC 3764\n', jam)
        if m4:
            jam = jam[:m4.end()] + '\tCALLFUNC ' + flag_token + '\n' + jam[m4.end():]
            print('F3764 refresh hook inserted')
        else:
            print('WARNING: FUNC 3764 not found; no auto refresh hook')

    # ---------- 道具70 守护纸大人：在我方出战登记(F1014)时给本队单位挂结界 ----------
    # F1014 只遍历 gs[◆Ｐｉｉ]（我方名册），把参战武将复制进 gs[0][aa]（aa=行動值+10），
    # 所以在这里写 [73]=1 只会命中我方，不会碰到敌方。
    if 70 in ids and os.environ.get('R7_BARRIER','1') != '0':
        marker = ("\tSH_GLOBALREF gs\n\tPUSH 0\n\tREF\n\tSH_LOCALREF aa\n\tREF\n"
                  "\tPUSH 61\n\tSH_LOCALREF loop\n\tITOLI\n\tLI_ASSIGN\n\tPOP")
        add = ("\n\tSH_GLOBALREF gs\n\tPUSH 0\n\tREF\n\tSH_LOCALREF aa\n\tREF\n"
               "\tPUSH 73\n\tPUSH 1\n\tITOLI\n\tLI_ASSIGN\n\tPOP\n"
               "\tSH_GLOBALREF gs\n\tPUSH 0\n\tREF\n\tSH_LOCALREF aa\n\tREF\n"
               "\tPUSH 72\n\tPUSH 2359\n\tITOLI\n\tLI_ASSIGN\n\tPOP")
        if marker in jam:
            jam = jam.replace(marker, marker + add, 1)
            print('F1014 barrier write inserted (our roster only)')
        else:
            print('WARNING: F1014 marker not found; barrier hook skipped')
    # ---------- 道具85 招财猫：全部队每回合+1兵，去掉“装备者本回合不能行动” ----------
    # 原逻辑：若 85 有人装备(アイテム保有者番号>0) → aa2+=1，并把该持有者的 [8](行動) 置 1（不能行动）。
    # 改法：删掉持有者门槛与 [8]=1，只保留 aa2+=1；配置里写了 85 就每回合给我方全部队 +1 兵。
    if 85 in ids and os.environ.get('R7_CAT', '1') != '0':
        tok85 = '傾僀僥儉曐桳幰斣崋'
        pat85 = re.compile(
            r"\tPUSH 85\n\tITOLI\n\tCALLFUNC " + tok85 + r"\n\tPUSH 0\n\tNOTE\n\tIFZ (0x[0-9a-f]+)\n"
            r"\tPUSHLOCALPAGE\n\tPUSH 8\n\tPUSH 1\n\tITOLI\n\tLI_PLUSA\n\tPOP\n"
            r"\tSH_GLOBALREF gs\n\tSH_LOCALREF ii\n\tREF\n\tPUSH 85\n\tITOLI\n"
            r"\tCALLFUNC " + tok85 + r"\n\tREF\n\tPUSH 8\n\tPUSH 1\n\tITOLI\n\tLI_ASSIGN\n\tPOP\n"
            r"\tJUMP \1\n")
        new85 = "\tPUSHLOCALPAGE\n\tPUSH 8\n\tPUSH 1\n\tITOLI\n\tLI_PLUSA\n\tPOP\n"
        jam, n85 = pat85.subn(lambda mm: new85, jam, count=1)
        if n85:
            print('item85 (招财猫) patched: all-unit +1 soldier, no immobilize')
        else:
            print('WARNING: item85 block not found; skipped')

    # ---------- 三种神器（33 帝巾 / 34 帝剑 / 35 帝戒）：组合判定改成我方全员 ----------
    # F1068 里 33/34/35 不是单条判定，而是 "槽==33 或 ==34 (或 ==35)" 的或链，下面挂两段加成：
    #   第一段 +1 攻击/防御/智力/技数；第二段 +1 探索/交涉/建设。
    # 把整条或链换成 阵营==◆Ｐｉｉ 后，配置里写 33/34/35 就相当于给我方全员发这三件神器的属性。
    # 标签（l1..l5）从源码动态捕获，因此旧版/新版 AIN 都能匹配。
    if any(i in ids for i in (33, 34, 35)) and os.environ.get('R7_REGA', '1') != '0':
        pre_g = ("\tSH_GLOBALREF gs\n\tSH_LOCALREF ii2\n\tREF\n\tSH_LOCALREF iic\n\tREF\n"
                 "\tPUSH 53\n\tREF\n")
        rega_pat = re.compile(
            pre_g + r"\tPUSH 33\n\tEQUALE\n\tIFNZ (?P<l1>0x[0-9a-f]+)\n" +
            pre_g + r"\tPUSH 34\n\tEQUALE\n\tIFNZ (?P=l1)\n" +
            r"\tPUSH 0\n\tJUMP (?P<l2>0x[0-9a-f]+)\n(?P=l1):\n\tPUSH 1\n(?P=l2):\n"
            r"\tIFNZ (?P<l3>0x[0-9a-f]+)\n" +
            pre_g + r"\tPUSH 35\n\tEQUALE\n\tIFNZ (?P=l3)\n" +
            r"\tPUSH 0\n\tJUMP (?P<l4>0x[0-9a-f]+)\n(?P=l3):\n\tPUSH 1\n(?P=l4):\n\tIFZ (?P<l5>0x[0-9a-f]+)\n")
        n = 0
        while True:
            mr = rega_pat.search(jam)
            if not mr:
                break
            new_r = "\tSH_LOCALREF ii2\n\tSH_GLOBALREF " + pii + "\n\tEQUALE\n\tIFZ " + mr.group('l5') + "\n"
            jam = jam[:mr.start()] + new_r + jam[mr.end():]
            n += 1
        print('three regalia blocks patched:', n)

    # ---------- 道具50 丹下犬：我方全员每回合可再行动一次 ----------
    # 原版：某武将装备时，行动后把该武将 [8] 清 0 再给一次行动（G_F[25] 防重复）。
    # 改成：配置里写 50 时，把本回合已行动的(我方、带标记、[8]==1)武将全部清 0，实现全队再行动。
    if 50 in ids and os.environ.get('R7_DOG', '1') != '0':
        pat50 = re.compile(
            r"\tPUSH 50\n\tITOLI\n\tCALLFUNC 傾僀僥儉曐桳幰斣崋\n\tLI_ASSIGN\n\tPOP\n"
            r"\tSH_GLOBALREF 俧俥\n\tPUSH 25\n\tREF\n\tPUSH 0\n\tEQUALE\n\tIFZ (?P<a>0x[0-9a-f]+)\n"
            r"\tSH_LOCALREF aa\n\tPUSH 0\n\tNOTE\n\tIFZ (?P=a)\n\tPUSH 1\n\tJUMP (?P<b>0x[0-9a-f]+)\n"
            r"(?P=a):\n\tPUSH 0\n(?P=b):\n\tIFZ (?P<c>0x[0-9a-f]+)\n"
            r"\tSH_GLOBALREF gs\n\tSH_LOCALREF ii\n\tREF\n\tSH_LOCALREF aa\n\tREF\n"
            r"\tPUSH 8\n\tREF\n\tPUSH 1\n\tEQUALE\n\tIFZ (?P=c)\n\tPUSH 1\n\tJUMP (?P<d>0x[0-9a-f]+)\n"
            r"(?P=c):\n\tPUSH 0\n(?P=d):\n\tIFZ (?P<e>0x[0-9a-f]+)\n")
        m50 = pat50.search(jam)
        if m50:
            E = m50.group('e')
            new50_t = ("\tSH_GLOBALREF 俧俥\n\tPUSH 25\n\tREF\n\tPUSH 0\n\tEQUALE\n\tIFZ @E@\n"
                       "\tSH_LOCALASSIGN iic 0\n"
                       "C50_LOOP:\n\tSH_LOCALREF iic\n\tPUSH 61\n\tLT\n\tIFZ C50_DONE\n"
                       "\tSH_GLOBALREF gs\n\tSH_LOCALREF ii\n\tREF\n\tSH_LOCALREF iic\n\tREF\n"
                       "\tPUSH 1\n\tREF\n\tPUSH 0\n\tNOTE\n\tIFZ C50_NEXT\n"
                       "\tSH_GLOBALREF gs\n\tSH_LOCALREF ii\n\tREF\n\tSH_LOCALREF iic\n\tREF\n"
                       "\tPUSH 72\n\tREF\n\tPUSH 2359\n\tEQUALE\n\tIFZ C50_NEXT\n"
                       "\tSH_GLOBALREF gs\n\tSH_LOCALREF ii\n\tREF\n\tSH_LOCALREF iic\n\tREF\n"
                       "\tPUSH 8\n\tREF\n\tPUSH 1\n\tEQUALE\n\tIFZ C50_NEXT\n"
                       "\tSH_GLOBALREF gs\n\tSH_LOCALREF ii\n\tREF\n\tSH_LOCALREF iic\n\tREF\n"
                       "\tPUSH 8\n\tPUSH 0\n\tITOLI\n\tLI_ASSIGN\n\tPOP\n"
                       "\tSH_GLOBALREF 俧俥\n\tPUSH 25\n\tPUSH 1\n\tITOLI\n\tLI_ASSIGN\n\tPOP\n"
                       "C50_NEXT:\n\tSH_LOCALINC iic\n\tJUMP C50_LOOP\n"
                       "C50_DONE:\n\tSH_GLOBALREF 俧俥\n\tPUSH 25\n\tREF\n\tPUSH 1\n\tEQUALE\n\tIFZ @E@\n"
                       "\tPUSH 5050\n\tITOLI\n\tPUSH 0\n\tPUSH 0\n\tCALLFUNC 俽俵\n\tJUMP @E@\n")
            new50 = new50_t.replace("@E@", E)
            jam = jam[:m50.start()] + new50 + jam[m50.end():]
            print('item50 (丹下犬) patched: all-player extra action')
        else:
            print('WARNING: item50 block not found; skipped')

    # ---------- 个人战（F992 物理 / F993 魔法）：把合战用的伤害类道具也接进来 ----------
    if os.environ.get('R7_DUEL', '1') != '0':
        want_atk = [i for i in (58, 61, 63) if i in ids]
        want_def = [i for i in (65, 66, 67) if i in ids]
        if want_atk or want_def:
            def duel_block(tag, ret_label):
                b = []
                if want_atk:
                    b += ['\tSH_GLOBALREF gs', '\tSH_LOCALREF ii', '\tREF',
                          '\tSH_LOCALREF iic', '\tREF', '\tPUSH 72', '\tREF',
                          '\tPUSH 2359', '\tEQUALE', '\tIFZ ' + tag + 'ATKEND']
                    for it in want_atk:
                        if it == 58:
                            b += ['\tPUSHLOCALPAGE', '\tPUSH 11', '\tSH_LOCALREF aa3', '\tPUSH 120',
                                  '\tITOLI', '\tCALLFUNC 攞棪寁嶼娭悢', '\tLI_ASSIGN', '\tPOP']
                        elif it == 61:
                            b += ['\tPUSHLOCALPAGE', '\tPUSH 11', '\tSH_LOCALREF aa3', '\tPUSH 50',
                                  '\tADD', '\tLI_ASSIGN', '\tPOP']
                        elif it == 63:
                            b += ['\tPUSHLOCALPAGE', '\tPUSH 11', '\tSH_LOCALREF aa3', '\tPUSH 100',
                                  '\tADD', '\tLI_ASSIGN', '\tPOP']
                    b += [tag + 'ATKEND:']
                if want_def:
                    b += ['\tSH_GLOBALREF gs', '\tSH_LOCALREF ii', '\tREF',
                          '\tSH_LOCALREF iic2', '\tREF', '\tPUSH 72', '\tREF',
                          '\tPUSH 2359', '\tEQUALE', '\tIFZ ' + tag + 'DEFEND']
                    for it in want_def:
                        if it == 65:
                            b += ['\tPUSHLOCALPAGE', '\tPUSH 11', '\tSH_LOCALREF aa3', '\tPUSH 50',
                                  '\tSUB', '\tLI_ASSIGN', '\tPOP']
                        elif it == 66:
                            b += ['\tPUSHLOCALPAGE', '\tPUSH 11', '\tSH_LOCALREF aa3', '\tPUSH 100',
                                  '\tSUB', '\tLI_ASSIGN', '\tPOP']
                        elif it == 67:
                            b += ['\tPUSHLOCALPAGE', '\tPUSH 11', '\tSH_LOCALREF aa3', '\tPUSH 50',
                                  '\tITOLI', '\tCALLFUNC 攞棪寁嶼娭悢', '\tLI_ASSIGN', '\tPOP']
                    b += [tag + 'DEFEND:']
                b += ['\tSH_LOCALREF aa3', '\tRETURN']
                return '\n'.join(b)
            for fn, tag in ((992, 'DUE1_'), (993, 'DUE2_')):
                mf = re.search(r"(?ms)^FUNC %d\n(.*?)^ENDFUNC [^\n]*\n" % fn, jam)
                if not mf:
                    print('WARNING: FUNC', fn, 'not found')
                    continue
                body = mf.group(1)
                mt = re.search(r"(?m)^(0x[0-9a-f]+):\n\tSH_LOCALREF aa3\n\tRETURN\n", body)
                if not mt:
                    print('WARNING: duel tail not found in FUNC', fn)
                    continue
                new_b = (body[:mt.start()] + mt.group(1) + ":\n" + duel_block(tag, mt.group(1)) + "\n" + body[mt.end():])
                jam = jam[:mf.start(1)] + new_b + jam[mf.end(1):]
                print('duel items patched in FUNC', fn, 'atk', want_atk, 'def', want_def)

    # ---------- 46/47/48：把“战斗类型”限制去掉，任何战斗场合都生效 ----------
    # F988 里这三件是「槽判定 && 戦闘タイプ==N」两段条件，命中后把 77/78/79/80 各写 50。
    # 这里只中和紧邻 77=50 那段赋值的类型判定，其他用到戦闘タイプ的逻辑不动。
    if os.environ.get('R7_ALLBATTLE', '1') != '0' and any(i in ids for i in (46, 47, 48)):
        m9 = re.search(r'(?ms)^FUNC 988\n(.*?)^ENDFUNC [^\n]*\n', jam)
        if m9:
            body = m9.group(1).split('\n')
            changed = 0
            for i in range(len(body) - 3):
                if (body[i].strip() in ('SH_GLOBALREF 仧愴摤僞僀僾', 'SH_GLOBALREF 仧愴応僞僀僾')
                        and body[i + 1].strip().startswith('PUSH ')
                        and body[i + 2].strip() == 'EQUALE'):
                    window = '\n'.join(body[i:i + 45])
                    if '\tPUSH 77\n\tPUSH 50' in window:
                        body[i] = '\tPUSH 1'
                        body[i + 1] = '\tPUSH 1'
                        changed += 1
            jam = jam[:m9.start(1)] + '\n'.join(body) + jam[m9.end(1):]
            print('battle-type gates neutralized for 46/47/48:', changed)

    # ---------- 每回合生效道具（51/52/53/54）改成我方全员 ----------
    if os.environ.get('R7_TURN', '1') != '0':
        jam = patch_turn_items(jam, pii, {i for i in (51, 52, 53, 54) if i in ids})

    open(jsrc, 'w', encoding='utf-8', newline='\n').write(jam)

    cmd = [ALICE, 'ain', 'edit', '-c', jsrc,
           '--input-encoding', 'UTF-8', '--output-encoding', 'GB18030',
           '-o', OUT_AIN, BASE]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print('ASSEMBLE FAILED', r.returncode)
        print(r.stderr[-3000:])
        return 1
    print('assembled', OUT_AIN, os.path.getsize(OUT_AIN), 'bytes')

    # ---------- 构建后自检：反汇编成品，确认关键补丁都在 ----------
    chk_jam = os.path.join(HERE, "_verify.jam")
    r2 = subprocess.run([ALICE, "ain", "dump", "-c", "--input-encoding", "GB18030",
                         "--output-encoding", "UTF-8", "-o", chk_jam, OUT_AIN],
                        capture_output=True, text=True)
    if r2.returncode != 0:
        print("VERIFY FAILED: dump failed")
        return 1
    v = io.open(chk_jam, encoding="utf-8").read()
    def _fn_body(idx):
        m_ = re.search(r"(?ms)^FUNC %d\n(.*?)^ENDFUNC [^\n]*\n" % idx, v)
        return m_.group(1) if m_ else ""
    ok = True
    if 70 in ids:
        b1014 = _fn_body(1014)
        ok &= ("PUSH 73" in b1014)
    b930 = _fn_body(930)
    ok &= ("PUSH 38" in b930 and "PUSH 2359" in b930)
    if any(it in ids for it in range(31, 46)):
        b1068 = _fn_body(1068)
        ok &= ("SH_LOCALREF ii2" in b1068)
    if os.environ.get("R7_REFRESH", "1") != "0":
        b3764 = _fn_body(3764)
        ok &= ("CALLFUNC" in b3764)
    if os.environ.get("R7_TURN", "1") != "0" and any(i in ids for i in (51, 52, 53, 54)):
        b801 = _fn_body(801)
        ok &= ("TURN5" in b801 or "SH_LOCALASSIGN a1" in b801)
    try:
        os.remove(chk_jam)
    except OSError:
        pass
    if ok:
        print("VERIFY OK: 关键补丁均已出现在成品里")
    else:
        print("VERIFY FAILED: a patch pattern is missing, see dumped jam")
        return 1

    bak = os.path.join(game, 'rance7.ain.bak')
    if not os.path.exists(bak) and sha256(target) == base_sha:
        shutil.copy2(target, bak)
        print('已备份原版到', bak)
    shutil.copy2(OUT_AIN, target)
    io.open(LAST, 'w', encoding='utf-8').write(sha256(OUT_AIN))
    print('installed to', target)
    print('done. restart the game to apply.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
