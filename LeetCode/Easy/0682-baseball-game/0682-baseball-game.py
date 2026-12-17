class Solution:
    def calPoints(self, operations: list[str]) -> int:
        nums = []
        for op in operations:
            if len(nums) >= 2 and op == '+':
                record = nums[-1] + nums[-2]
                nums.append(record)
            elif op == 'D':
                B = nums[-1]
                record = B*2
                nums.append(record)
            elif op == 'C':
                nums.pop()
            else:
                nums.append(int(op))
            
            print(nums)

        return sum(nums)