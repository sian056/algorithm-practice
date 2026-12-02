from functools import cmp_to_key

def compare(a, b):
    if a + b < b + a:
        return 1
    elif a + b > b + a:
        return -1
    else:
        return 0
    
def solution(numbers):
    
    str_numbers = map(str, numbers)
    answer = ''.join(sorted(str_numbers, key=cmp_to_key(compare)))
    
    if answer[0] == '0':
        return "0"
    
    return answer