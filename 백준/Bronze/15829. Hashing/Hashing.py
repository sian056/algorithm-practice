r = 31
M = 1234567891

L = int(input())

string = input()
total = 0
for i in range(L):
    total += (ord(string[i]) - 96)*(r**i)

print(total % M)