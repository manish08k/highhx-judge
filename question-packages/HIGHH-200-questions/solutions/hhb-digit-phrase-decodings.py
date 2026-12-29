"""Reference solution: Ways To Decode The Ticker
Time: O(n)   Space: O(1)
"""
MOD = 1000000007

def _solve(ticker):
    a,b=0,1;prev=''
    for c in ticker:
        cur=(b if c!='0' else 0)+(a if prev and 10<=int(prev+c)<=26 else 0)
        a,b=b,cur%MOD;prev=c
    return b


class Solution:
    def digitPhraseDecodings(self, ticker):
        return _solve(ticker)
