"""Strict Tatoeba TSV parsing. Only the optional user details field may be absent.
Source: https://github.com/Tatoeba/tatoeba2/blob/a4ac8b693a21f4b851152b03d539bd68a04ce471/docs/cron/export.sh
No inferred user language level or license."""
import collections
def split_tsv(text):
    # splitlines() also splits Unicode control/paragraph separators within a field.
    return [line.removesuffix("\r").split("\t") for line in text.split("\n") if line.removesuffix("\r")]
def native_users(rows):
    levels=collections.defaultdict(set)
    rejected=collections.Counter()
    widths=collections.Counter()
    for row in rows:
        widths[len(row)]+=1
        if len(row)<3:
            rejected["missing_required_fields"]+=1;continue
        lang,level,user=row[:3]
        if lang!="cmn":
            rejected["wrong_language"]+=1;continue
        if not user or user in ("\\N","NULL") or user!=user.strip() or any(ord(c)<32 for c in user):
            rejected["missing_or_invalid_username"]+=1;continue
        if level not in ("0","1","2","3","4","5"):
            rejected["unknown_level"]+=1
            levels[user].add("unknown");continue
        levels[user].add(level)
    native={u for u,ls in levels.items() if ls=={"5"}}
    return native,{"rowWidths":dict(widths),"rejected":dict(rejected),"validUsers":len(levels),"conflictingLevels":sum(len(ls)>1 for ls in levels.values()),"nativeUsers":len(native)}
def audio_rows(rows):
    valid=[];rejected=collections.Counter();by_id=collections.defaultdict(set)
    for row in rows:
        if len(row)!=5 or not row[0].isascii() or not row[0].isdigit() or not row[1].isascii() or not row[1].isdigit():
            rejected["malformed_audio_row"]+=1;continue
        by_id[row[1]].add(tuple(row))
    for aid,records in by_id.items():
        if len(records)!=1:
            rejected["conflicting_audio_metadata"]+=len(records);continue
        valid.append(next(iter(records)))
    return valid,dict(rejected)
