list_ = list(map(int, input().split()))

prev = list_[0]
if prev == 1:
    type = 'ascending'
    for i in range(7):
        if list_[i+1] == list_[i] + 1:
            continue
        else:
            type = 'mixed'
            break

elif prev == 8:
    type = 'descending'
    for i in range(7):
        if list_[i+1] == list_[i] - 1:
            continue
        else:
            type = 'mixed'
            break
else:
    type = 'mixed'


print(type)
    