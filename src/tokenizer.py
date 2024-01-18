from fsm import Action, Event, FSM, States
from normalize import CharToken
from roman import convRoman


class Tokenizer:
    def __init__(self) -> None:
        self.formula: str = ""
        self.Tokens: list[dict] = []


    def setFormula(self, formula: str):
        self.formula = formula
        self.Tokens = []


    def getSingleTokens(self):
        for index, char in enumerate(self.formula):
            pattern = CharToken.undefined
            if      char in ['X','V','I','Z']:  pattern = CharToken.RomanNum
            elif    char == 'i':                pattern = CharToken.i
            elif    char.isspace():             pattern = CharToken.space
            elif    char.isdigit():             pattern = CharToken.digit
            elif    char.isalpha():             pattern = CharToken.letter
            elif    char == '.':                pattern = CharToken.dot
            self.Tokens.append({"char": char, "pattern": pattern, "position": index})


    def getMultiTokens(self, i=0):
        tempTokens = []
        while i < len(self.Tokens):
            token = self.Tokens[i]

            if token['pattern'] in [CharToken.digit]:
                j = self.fsmGroup(i, [CharToken.digit])
                string = ''.join([self.Tokens[j]['char'] for j in range(i,i+j)])
                tempTokens.append(
                    {'char':string,
                     'pattern':CharToken.seqOfDigit}); i+=j

            elif token['pattern'] in [CharToken.RomanNum]:
                j = self.fsmGroup(i, [CharToken.RomanNum, CharToken.i])
                tempTokens.append(
                    {'char':''.join([self.Tokens[j]['char'] for j in range(i,i+j)]),
                     'pattern':CharToken.seqOfRoman}); i+=j

            elif token['pattern'] in [CharToken.letter, CharToken.i]:
                j = self.fsmGroup(i, [CharToken.letter, CharToken.dot, CharToken.i])
                tempTokens.append(
                    {'char':''.join([self.Tokens[j]['char'] for j in range(i,i+j)]).replace(' ', ''),
                     'pattern':CharToken.seqOfLetter}); i+=j

            else:
                tempTokens.append({'char':token['char'], 'pattern':token['pattern']})
                i+=1
        self.Tokens = tempTokens


    def fsmGroup(self, i, pattern):
        def getToken():
            return Event.ACCEPT if i+fsm.counter<len(self.Tokens) and self.Tokens[i+fsm.counter]['pattern'] in pattern else Event.REJECT
        
        routes = [{'currState':States.S,      'event':Event.ACCEPT, 'newState': States.S,      'action': getToken},
                  {'currState':States.S,      'event':None,         'newState': States.REJECT, 'action': Action.reject},
                  {'currState':States.REJECT, 'event':Event.REJECT, 'newState': States.STOP,   'action': None}]
        
        fsm = FSM(routes = routes, action = getToken)
        fsm.run()
        return fsm.counter