"""Fit generated narration before alignment, while preserving opening, facts and close."""
import re

PROTECTED=re.compile(
    r"\d|[%$₹€]|\b(?:never|not|no|if|unless|except|but|risk|loss|advice|illustrat\w*|example|"
    r"hypothetical|disclaimer|warning|source|first|second|third|finally|step)\b|जोखिम|नहीं|अगर|लेकिन",
    re.I)


def edit_for_runtime(narration,actual,target):
    """Remove the most redundant full sentences first. Never fabricate extra copy."""
    if not target or actual<=target+max(5,target*.15):
        return narration
    lines=re.split(r'(?<=[.!?।])\s+',narration.strip())
    if len(lines)<4:
        return narration
    tokens=[set(re.findall(r'\w{4,}',line.lower())) for line in lines]
    limit=round(len(narration.split())*target/actual)
    keep=set(range(len(lines)))
    length=len(narration.split())
    while length>limit:
        choices=[]
        for i in sorted(keep-{0,len(lines)-1}):
            n=len(lines[i].split())
            if PROTECTED.search(lines[i]) or length-n<limit*.94:
                continue
            repetition=max(len(tokens[i]&tokens[j])/max(1,len(tokens[i])) for j in keep if i!=j)
            choices.append((repetition,-abs(length-n-limit),i,n))
        if not choices:
            break
        _,_,i,n=max(choices)
        keep.remove(i)
        length-=n
    return ' '.join(lines[i] for i in sorted(keep)) if len(keep)<len(lines) else narration


def tempo(actual,target):
    if not target or actual<=0 or abs(actual-target)<=max(5,target*.15):
        return 1
    return min(1.13,max(.88,actual/target))
