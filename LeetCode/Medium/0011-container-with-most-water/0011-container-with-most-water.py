class Solution:
    def maxArea(self, height: list[int]) -> int:
        left, right = 0, len(height)-1
        max_water = 0
        while left < right:
            curr_water = (right-left)*(min(height[left], height[right]))
            if max_water < curr_water:
                max_water = curr_water
            
            if height[left] <= height[right]:
                left += 1
            else:
                right -= 1
        
        return max_water
