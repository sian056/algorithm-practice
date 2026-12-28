import sys

N, M = map(int, sys.stdin.readline().rstrip().split())

pokemon_bynum = {}
for i in range(1, N+1):
    pokemon_bynum[i] = sys.stdin.readline().rstrip()

pokemon_byalpha = {v: k for k,v in pokemon_bynum.items()}
#print(pokemon_bynum)
#print(pokemon_byalpha)

for i in range(M):
    q = sys.stdin.readline().rstrip()

    if q.isalpha():
        print(pokemon_byalpha.get(q))
    else:
        print(pokemon_bynum.get(int(q)))