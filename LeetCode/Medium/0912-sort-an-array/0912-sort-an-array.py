class Solution:
    def sortArray(self, nums: list[int]) -> list[int]:
        def merge(A, B):
            A_idx = B_idx = 0
            merged = []
            while A_idx < len(A) and B_idx < len(B):
                if A[A_idx] < B[B_idx]:
                    merged.append(A[A_idx])
                    A_idx += 1
                else:
                    merged.append(B[B_idx])
                    B_idx += 1
            
            if A_idx >= len(A):
                merged.extend(B[B_idx:])
            else:
                merged.extend(A[A_idx:])

            return merged
        
        def merge_sort(arr):
            if len(arr) <= 1:
                return arr
            
            mid = len(arr) // 2
            left = arr[:mid]
            right = arr[mid:]

            left = merge_sort(left)
            right = merge_sort(right)

            return merge(left, right)

        return merge_sort(nums)