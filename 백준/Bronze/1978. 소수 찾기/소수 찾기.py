N = int(input())
test_list = list(map(int, input().split()))

answer = 0
for t in test_list:
    if t == 1:
        continue
    else:
        prime = True
        for i in range(2,t//2+1):
            if t % i == 0:
                prime = False
                break
        
        if prime == True:
            answer += 1

print(answer)