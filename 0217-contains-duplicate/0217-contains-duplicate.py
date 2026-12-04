class Solution:
    def containsDuplicate(self, nums: list[int]) -> bool:
        set_nums = list(set(nums))
        nums.sort()
        set_nums.sort()
        if nums == set_nums:
            return False
        else:
            return True