import re
L = open('D:/dev/verrazano-1980_dl/objaverse/indice.tsv', encoding='utf-8', errors='replace').read().splitlines()
print(len(L), L[:3])
for w in ['elephant', 'flamingo', 'lion', 'tiger', 'gorilla', 'sea ?lion|seal', 'tortoise', 'camel', 'antelope|gazelle', 'alligator|crocodile', 'rhino', 'bear', 'duck', 'monkey|chimp|orangutan', 'bench', 'trash ?can']:
    r = []
    for l in L:
        p = l.split('\t')
        if re.search(r'\b(%s)s?\b' % w, l, re.I):
            r.append(p)
    r = [p for p in r if re.search(r'\b(%s)s?\b' % w, '\t'.join(p[1:3]), re.I)]
    r = [p for p in r if re.search(r'low ?poly|animal|realistic|zoo', '\t'.join(p), re.I)]
    print('##', w, len(r))
    for p in r[:7]:
        print('   ', ' | '.join(x[:60] for x in p[:7]))
