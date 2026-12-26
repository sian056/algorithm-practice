class Solution:
    def maxProfit(self, prices: list[int]) -> int:
        
        slow = 0
        max_profit = 0

        for fast in range(1, len(prices)):
            profit = prices[fast] - prices[slow]
            
            if profit <= 0:
                slow = fast

            if profit > max_profit:
                max_profit = profit
            
        return max_profit