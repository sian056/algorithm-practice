import sys

N = int(sys.stdin.readline())

num_list = list(map(int, sys.stdin.readline().split()))

num_list.sort()

left, right = 0, len(num_list) - 1

min_left, min_right = left, right
curr_min = abs(num_list[left] + num_list[right])

while left < right:
    total = num_list[left] + num_list[right]

    if abs(total) < curr_min:
        curr_min = abs(total)
        min_left = left
        min_right = right
 
    if total == 0:
        break
    elif total > 0 :
        right -= 1
    else:
        left += 1

print(num_list[min_left], num_list[min_right]) 