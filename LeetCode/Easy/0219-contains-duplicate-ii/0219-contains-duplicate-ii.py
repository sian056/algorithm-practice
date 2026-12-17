class Solution:
    def containsNearbyDuplicate(self, nums: list[int], k: int) -> bool:
        window = set()
        # 고정된 크기 윈도우 비교면 포인터 하나만 사용하는 것과 같다.
        for fast in range(len(nums)):
            if nums[fast] in window:
                return True
            window.add(nums[fast])
            if len(window) > k:
                window.remove(nums[fast-k]) # 가장 오래된 원소 지우기
        
        return False