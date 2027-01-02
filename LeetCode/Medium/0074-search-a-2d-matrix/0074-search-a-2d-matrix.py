class Solution:
    def searchMatrix(self, matrix: list[list[int]], target: int) -> bool:
        #0,0 0,1 0,2 0,3 0~3 // 4 0행 
        #1,0 1,1 1,2 1,3 4~7 // 4 1행 

        m, n = len(matrix[0]), len(matrix)
        
        left, right = 0, m*n - 1

        while left <= right:
            mid = (right - left)//2 + left

            if matrix[mid//m][mid%m] == target:
                return True
            elif matrix[mid//m][mid%m] < target:
                left = mid + 1
            else:
                right = mid - 1
        
        return False