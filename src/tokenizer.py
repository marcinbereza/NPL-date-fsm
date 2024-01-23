from fsm import Action, Event, FSM, States
from normalize import CharToken
from roman import convRoman

import re


class Tokenizer:
    def __init__(self) -> None:
        self.formula: str = ""
        self.Tokens: list[dict] = []


    def setFormula(self, formula: str):
        self.formula = formula
        self.Tokens = []


    def getSingleTokens(self):
        '''Dzieli ciąg znaków na pojedyncze symbole, przypisując im znaczenie.'''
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
        '''Rozpoznaje pojedyncze symbole i wywołuję FSM z odpowiednimi
        parametrami w celu złączenia znaków z tej samej grupy.'''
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
        '''Łączy pojedyncze symbole w ciągi liczb arabskich, rzyskich lub słów.'''
        def getToken():
            return Event.ACCEPT if i+fsm.counter<len(self.Tokens) and self.Tokens[i+fsm.counter]['pattern'] in pattern else Event.REJECT
        
        routes = [{'currState':States.S,      'event':Event.ACCEPT, 'newState': States.S,      'action': getToken},
                  {'currState':States.S,      'event':None,         'newState': States.REJECT, 'action': Action.reject},
                  {'currState':States.REJECT, 'event':Event.REJECT, 'newState': States.STOP,   'action': None}]
        
        fsm = FSM(routes = routes, action = getToken)
        fsm.run()
        return fsm.counter


    def getReduce(self):
        '''Wyszukujemy charakterystyczne napisy zmieniające znaczenie
        daty, a następnie przekształcamy je do jednakowej formy.
        Frazy, które nie mają znaczenia w tym kontekście są eliminowane.'''
        tempTokens = []
        for token in self.Tokens:
            if token['pattern']==CharToken.seqOfLetter:
                if re.search(r'^pierwsz[ay]$',  token['char']):                          tempTokens.append({'char':'1',  'pattern':CharToken.seqOfDigit})        #pierwsza
                elif re.search(r'^drug[aie]$',   token['char']):                         tempTokens.append({'char':'2',  'pattern':CharToken.seqOfDigit})        #druga
                elif re.search(r'^ty[s]\.?$',    token['char']):                         tempTokens.append({'char':'tys','pattern':CharToken.thousand})          #tys
                elif re.search(r'^ostatnia$',    token['char']):                         tempTokens.append({'char':'4',  'pattern':CharToken.seqOfDigit})        #ost
                elif re.search(r'^ost.ćw.',      token['char']):                         tempTokens.append({'char':'4',  'pattern':CharToken.seqOfDigit});tempTokens.append({'char':'ćw', 'pattern':CharToken.ćwiartka})        #ost.ćw
                elif re.search(r'^[pP]ocz\.?([aą]tek)?$|^p\.$', token['char']) :         tempTokens.append({'char':'1',  'pattern':CharToken.seqOfDigit});tempTokens.append({'char':'dekada', 'pattern':CharToken.dekada})
                elif re.search(r'^[kK]o[nń]\.?(iec)?$|^k.$', token['char']) :            tempTokens.append({'char':'10', 'pattern':CharToken.seqOfDigit});tempTokens.append({'char':'dekada', 'pattern':CharToken.dekada})
                elif re.search(r'^[oO]k.?\.?$|^[Oo]koo?[lł]o$|^c\.?$|^[Cc]a\.?$', token['char']):  tempTokens.append({'char':'ok.','pattern':CharToken.okolo})
                elif re.search(r'^[Oo]k\.? ?poł\.$', token['char']):                     tempTokens.append({'char':'ok.','pattern':CharToken.okolo});tempTokens.append({'char': 'poł', 'pattern':CharToken.połowa})
                
                elif re.search(r'^ty[s]\.?[aA]\.?[dDCc]\.?$', token['char']):            tempTokens.append({'char': 'tys.', 'pattern':CharToken.thousand});tempTokens.append({'char': 'p.n.e.', 'pattern':CharToken.before}) #tys.a.c
                elif re.search(r'^ty[s]\.?p\.?n\.?e\.?$', token['char']):                tempTokens.append({'char': 'tys.', 'pattern':CharToken.thousand});tempTokens.append({'char': 'p.n.e.', 'pattern':CharToken.before}) #tys.p.n.e

                elif re.search(r'^[pP]o?o?[lł](ow[ay])?\.?$', token['char']):            tempTokens.append({'char': 'poł', 'pattern':CharToken.połowa})          #połowa
                
                elif re.search(r'^[wr]?.?\.?[aA]\.?[dDCc]\.?$', token['char']):          tempTokens.append({'char': 'p.n.e.', 'pattern':CharToken.before})       #a.c. | a.d.
                elif re.search(r'^[wr]?\.?p.?\.?n\.?e\.?$', token['char']):              tempTokens.append({'char': 'p.n.e.', 'pattern':CharToken.before})       #p.n.e

                elif re.search(r'^[wr]?\.?n\.?e\.?$|^n\.$', token['char']):               tempTokens.append({'char': 'n.e.', 'pattern':CharToken.after})        #n.e
                elif re.search(r'^[cćś]\.?w\.?.?(ier[cć])?|^ć\.', token['char']):        tempTokens.append({'char': 'ćw',    'pattern': CharToken.ćwiartka})     #ćwierć
                elif re.search(r'^[Ll]\.|^[Ll]a?t.?|^lecie?', token['char']):            tempTokens.append({'char': 'lata',  'pattern': CharToken.lata})         #lata
                elif re.search(r'^prze[łl]om?', token['char']):                          tempTokens.append({'char': 'lata',  'pattern': CharToken.lata})         #przełom
                elif re.search(r'^tee?rcja', token['char']):                             tempTokens.append({'char': 'tercja','pattern': CharToken.tercja})       #tercja
                elif re.search(r'^dekad[eay]', token['char']):                           tempTokens.append({'char': 'dekada','pattern': CharToken.dekada})

                elif re.search(r'^dziesi[aąeę]tn?e?', token['char']):                    tempTokens.append({'char': '10', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^dwu(dzieste?)?(ych)?', token['char']):                 tempTokens.append({'char': '20', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^trzy(dzieste?)?(ych)?', token['char']):                tempTokens.append({'char': '30', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^czter(dzieste?)?(ych)?', token['char']):               tempTokens.append({'char': '40', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^pięć(dziesi[aą]te?)?(ych)?', token['char']):           tempTokens.append({'char': '50', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^sześć(dziesi[aą]te?)?(ych)?', token['char']):          tempTokens.append({'char': '60', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^siedem(dziesi[aą]te?)?(ych)?', token['char']):         tempTokens.append({'char': '70', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^osiem(dziesi[aą]te?)?(ych)?', token['char']):          tempTokens.append({'char': '80', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^dziewi[eę][cć](dziesi[aą]te?)?(ych)?', token['char']): tempTokens.append({'char': '90', 'pattern': CharToken.seqOfDigit})

                elif re.search(r'^sty(cze[ńn])?|stycznia',   token['char']):             tempTokens.append({'char': '01', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^luty|^lutego',             token['char']):             tempTokens.append({'char': '02', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^marzec|^marca',            token['char']):             tempTokens.append({'char': '03', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^kwiecie[ńn]|^kwietnia',    token['char']):             tempTokens.append({'char': '04', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^maja?',                    token['char']):             tempTokens.append({'char': '05', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^czerwiec|^czerwca|^[Jj]uin',token['char']):            tempTokens.append({'char': '06', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^lipiec|^lipca',            token['char']):             tempTokens.append({'char': '07', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^sier(pie[ńn])?|^sierpnia', token['char']):             tempTokens.append({'char': '08', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^wrzesie[ńn]|września|^aout$',token['char']):           tempTokens.append({'char': '09', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^pa[żzź](dziernik)?a?',     token['char']):             tempTokens.append({'char': '10', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^listopada?',               token['char']):             tempTokens.append({'char': '11', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^grudzie[ńn]|^grudnia',     token['char']):             tempTokens.append({'char': '12', 'pattern': CharToken.seqOfDigit})

                elif re.search(r'^wojn[aye]', token['char']):                tempTokens.append({'char': token['char'], 'pattern': CharToken.wojna})
                elif re.search(r'^w\.?(iek)?u?$', token['char']):            tempTokens.append({'char': 'w.', 'pattern':CharToken.wiek})
            # elif token['pattern']==CharToken.dot:                           tempTokens.append({'char':token['char'], 'pattern':token['pattern']}) 

            elif token['pattern'] in [CharToken.undefined, CharToken.space, CharToken.dot]: None
            else: tempTokens.append({'char':token['char'], 'pattern':token['pattern']})
        self.Tokens = tempTokens


    def copy(self, i=1):
        '''Usuwa powielone tokeny jeden po drugim, np.: 1. 1. seq ---> 1. seq'''
        while i < len(self.Tokens):
            if self.Tokens[i-1] == self.Tokens[i]:
                self.Tokens.remove(self.Tokens[i])
            else:
                i+=1