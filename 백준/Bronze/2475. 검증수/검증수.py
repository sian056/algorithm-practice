sum = 0
for l in list(map(int, input().split())):
    sum += l**2

print(sum%10)