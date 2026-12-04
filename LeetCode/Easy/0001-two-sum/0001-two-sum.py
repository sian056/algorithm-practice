class Solution:
    def twoSum(self, nums: list[int], target: int) -> list[int]:
        for i in range(len(nums)):
            goal = target-nums[i]
            if goal in nums[i+1:]:
                i2 = nums.index(goal, i+1)
                i1 = i
                break
        
        return [i1, i2]


        