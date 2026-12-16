class Solution:
    def moveZeroes(self, nums: list[int]) -> None:
        """
        Do not return anything, modify nums in-place instead.
        """
        slow = 0

        for fast in range(1, len(nums)):
            if nums[slow] == 0:
                if nums[fast] == 0:
                    continue
                else:
                    nums[slow], nums[fast] = nums[fast], nums[slow]
            slow += 1
