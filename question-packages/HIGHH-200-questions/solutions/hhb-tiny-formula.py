"""Reference solution: Evaluate The Price Formula
Time: O(n)   Space: O(n)
"""
def _solve(formula):
    s=formula;pos=0
    def peek():return s[pos] if pos<len(s) else ''
    def expr():
        nonlocal pos
        v=term()
        while peek() in ('+','-'):
            op=s[pos];pos+=1
            v=v+term() if op=='+' else v-term()
        return v
    def term():
        nonlocal pos
        v=factor()
        while peek()=='*':
            pos+=1;v*=factor()
        return v
    def factor():
        nonlocal pos
        if peek()=='(':
            pos+=1;v=expr();pos+=1;return v
        j=pos
        while peek().isdigit():pos+=1
        return int(s[j:pos])
    return expr()


class Solution:
    def tinyFormula(self, formula):
        return _solve(formula)
