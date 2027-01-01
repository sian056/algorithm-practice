class Solution:
    def longestConsecutive(self, nums: list[int]) -> int:
        nums = set(nums)
        max_len = 0

        for num in nums:
            curr = num
            if (curr - 1) not in nums:
                while (curr + 1) in nums:
                    curr += 1
            curr_len = curr - num + 1
            
            if curr_len > max_len:
                max_len = curr_len

        return max_len