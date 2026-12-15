class Solution:
    def twoSum(self, numbers: list[int], target: int) -> list[int]:
        total = len(numbers)
        for i in range(total-1):
            if target - numbers[i] in numbers[i+1:]:
                j = numbers.index(target - numbers[i],i+1)
                first = i + 1
                second = j + 1
                break
        
        return [first, second]