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



    def fsmGroup4(self, i, pattern):
        end, end2 = 0, 0
        def getToken():
            if i+fsm.counter<len(self.Tokens)-1 and self.Tokens[i+fsm.counter]['pattern'] in pattern:
                return Event.ACCEPT
            return Event.REJECT
        
        def checkW():
            if self.Tokens[i+fsm.counter]['pattern']==CharToken.wiek and self.Tokens[i+fsm.counter-1]['pattern']==CharToken.seqOfDigit: return Event.W
            elif self.Tokens[i+fsm.counter]['pattern']==CharToken.thousand: return Event.R
            elif self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfDigit and len(str(self.Tokens[i+fsm.counter]['char']))<=2: return Event.DIGIT
            elif self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfRoman: return Event.M
            return Event.REJECT
        
        def endW():
            nonlocal end
            end = 1
            self.Tokens[i+fsm.counter-1]['char'] = str(int(self.Tokens[i+fsm.counter-1]['char'])*100)
            return Event.END
        
        def endWW():
            nonlocal end2
            end2 = 1
            self.Tokens[i+fsm.counter-2]['char'] = str(int(self.Tokens[i+fsm.counter-2]['char'])*100)
            self.Tokens[i+fsm.counter-1]['char'] = str(int(self.Tokens[i+fsm.counter-1]['char'])*100)
            return Event.END
        
        def endT():
            nonlocal end
            end = 1
            if self.Tokens[i+fsm.counter-1]['pattern']==CharToken.seqOfRoman: self.Tokens[i+fsm.counter-1]['char'] = str(convRoman(self.Tokens[i+fsm.counter-1]['char'])*1000)
            elif self.Tokens[i+fsm.counter-1]['pattern']==CharToken.seqOfDigit: self.Tokens[i+fsm.counter-1]['char'] = str(int(self.Tokens[i+fsm.counter-1]['char'])*1000)
            return Event.END
        
        def endTT():
            nonlocal end2
            end2 = 1
            if self.Tokens[i+fsm.counter-1]['pattern']==CharToken.seqOfRoman:
                self.Tokens[i+fsm.counter-2]['char'] = str(convRoman(self.Tokens[i+fsm.counter-2]['char'])*1000)
                self.Tokens[i+fsm.counter-1]['char'] = str(convRoman(self.Tokens[i+fsm.counter-1]['char'])*1000)
                
            elif self.Tokens[i+fsm.counter-1]['pattern']==CharToken.seqOfDigit:
                self.Tokens[i+fsm.counter-2]['char'] = str(int(self.Tokens[i+fsm.counter-2]['char'])*1000)
                self.Tokens[i+fsm.counter-1]['char'] = str(int(self.Tokens[i+fsm.counter-1]['char'])*1000)
            return Event.END

        routes = [{'currState':States.S,    'event':Event.ACCEPT,   'newState': States.D,       'action': checkW},
                  {'currState':States.D,    'event':Event.W,        'newState': States.ACCEPT,  'action': endW},
                  {'currState':States.D,    'event':Event.R,        'newState': States.ACCEPT,  'action': endT},

                  {'currState':States.D,    'event':Event.M,        'newState': States.DM,      'action': getToken},
                  {'currState':States.DM,   'event':Event.ACCEPT,   'newState': States.DM,      'action': checkW},
                  {'currState':States.DM,   'event':Event.R,        'newState': States.ACCEPT,  'action': endTT},

                  {'currState':States.DM,   'event':None,           'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DM,   'event':Event.DIGIT,    'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DM,   'event':Event.W,        'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DM,   'event':Event.M,        'newState': States.REJECT,  'action': Action.reject},


                  {'currState':States.D,    'event':Event.DIGIT,    'newState': States.DD,      'action': getToken},
                  {'currState':States.DD,   'event':Event.ACCEPT,   'newState': States.DD,      'action': checkW},
                  {'currState':States.DD,   'event':Event.W,        'newState': States.ACCEPT,  'action': endWW},
                  
                  {'currState':States.D,    'event':None,           'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DD,   'event':None,           'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DD,   'event':Event.DIGIT,    'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DD,   'event':Event.R,        'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DD,   'event':Event.M,        'newState': States.REJECT,  'action': Action.reject},

                  {'currState':States.ACCEPT, 'event':Event.END,    'newState': States.STOP,    'action': None},
                  {'currState':States.REJECT, 'event':Event.REJECT, 'newState': States.STOP,    'action': None}]

        fsm = FSM(routes = routes, action = getToken, correct=[Event.ACCEPT, Event.W, Event.R, Event.END, Event.DIGIT, Event.M])
        fsm.run()

        if end: return 0, fsm.counter+1, 1
        if end2:return 0, fsm.counter+1, 2
        return 0, 1, 0

    def wiek(self, i=0):
        '''Jeżeli wiek zapisano liczbami arabskimi, należy wykryć taki przypadek i powiększyć taką cyfrę.\n
        Gdy pojawi się przyrostek "tys." również trzeba zwiększyć liczbę poprzedzającą.'''
        tempTokens = []
        while i < len(self.Tokens):
            token = self.Tokens[i]
            if token['pattern'] == CharToken.seqOfDigit:
                index, przesunięcie, end = self.fsmGroup4(i, [CharToken.seqOfDigit, CharToken.wiek, CharToken.thousand])
                if end==2:
                    tempTokens.append(
                        {'char': self.Tokens[i+index]['char'],
                        'pattern':CharToken.seqOfDigit})
                    tempTokens.append(
                        {'char': self.Tokens[i+index+1]['char'],
                        'pattern':CharToken.seqOfDigit})
                elif end==1:
                    tempTokens.append(
                        {'char': self.Tokens[i+index]['char'],
                        'pattern':CharToken.seqOfDigit})
                else:
                    tempTokens.append(
                        {'char': self.Tokens[i+index]['char'],
                        'pattern':self.Tokens[i+index]['pattern']})
                i+=przesunięcie

            elif token['pattern'] == CharToken.seqOfRoman:
                index, przesunięcie, end = self.fsmGroup4(i, [CharToken.seqOfRoman, CharToken.thousand])
                if end==2:
                    tempTokens.append(
                        {'char': self.Tokens[i+index]['char'],
                        'pattern':CharToken.seqOfDigit})
                    tempTokens.append(
                        {'char': self.Tokens[i+index+1]['char'],
                        'pattern':CharToken.seqOfDigit})
                elif end==1:
                    tempTokens.append(
                        {'char': self.Tokens[i+index]['char'],
                        'pattern':CharToken.seqOfDigit})
                else:
                    tempTokens.append(
                        {'char': self.Tokens[i+index]['char'],
                        'pattern':self.Tokens[i+index]['pattern']})
                i+=przesunięcie
            elif token['pattern'] in [CharToken.wiek, CharToken.thousand]:
                i+=1
            else:
                tempTokens.append({'char':token['char'], 'pattern':token['pattern']})
                i+=1
        self.Tokens = tempTokens


    def fsmGroup2(self, i, pattern):
        test = False
        dmy, ymd = 0, 0
        def getToken():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'get', i)

            if i+fsm.counter<len(self.Tokens)-1 and self.Tokens[i+fsm.counter]['pattern'] in pattern:
                return Event.ACCEPT
            return Event.REJECT
        
        def checkDY():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'dayYear', i)

            if self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfDigit:
                lenOfString = len(str(self.Tokens[i+fsm.counter]['char']))
                number = int(self.Tokens[i+fsm.counter]['char'])
                if      lenOfString<=2 and int(number)<=31 and int(number)>0:  return Event.D
                elif    lenOfString>1:    return Event.Y
            elif self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfRoman:
                if convRoman(self.Tokens[i+fsm.counter]['char'])<=12 and convRoman(self.Tokens[i+fsm.counter]['char'])>0: return Event.M
            return Event.REJECT

        def checkDM():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'month', i)

            if self.Tokens[i+fsm.counter]['pattern'] in [CharToken.seqOfDigit, CharToken.seqOfRoman]:
                number=0
                pattern = self.Tokens[i+fsm.counter]['pattern']
                if pattern == CharToken.seqOfRoman:
                    number = convRoman(self.Tokens[i+fsm.counter]['char'])
                    if len(str(number))==1: number='0'+str(number)
                elif pattern == CharToken.seqOfDigit:   number = self.Tokens[i+fsm.counter]['char']

                lenOfString = len(str(number))
                if lenOfString<=2 and int(number)<=12 and int(number)>0:      return Event.M
                elif lenOfString<=2 and int(number)<=31 and int(number)>0:    return Event.D
                elif lenOfString>1 and self.Tokens[i+fsm.counter-1]['pattern'] == CharToken.seqOfDigit and len(self.Tokens[i+fsm.counter-1]['char'])<=2 and int(self.Tokens[i+fsm.counter-1]['char'])<=12:
                    return Event.Y
            return Event.REJECT
        
        def checkM():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'month', i)

            if self.Tokens[i+fsm.counter]['pattern'] in [CharToken.seqOfDigit, CharToken.seqOfRoman]:
                number = 0
                pattern = self.Tokens[i+fsm.counter]['pattern']
                if pattern == CharToken.seqOfRoman:
                    number = convRoman(self.Tokens[i+fsm.counter]['char'])
                    if len(str(number))==1: number='0'+str(number)
                elif pattern == CharToken.seqOfDigit:   number = self.Tokens[i+fsm.counter]['char']

                lenOfString = len(str(number))
                if lenOfString==2 and int(number)<=12 and int(number)>0:  return Event.M
            return Event.REJECT

        def checkY():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'year', i)
            
            if self.Tokens[i+fsm.counter]['pattern'] == CharToken.seqOfDigit:
                lenOfString = len(str(self.Tokens[i+fsm.counter]['char']))
                if lenOfString<=2 and int(self.Tokens[i+fsm.counter]['char'])<=31:  return Event.D
                elif lenOfString>1:  return Event.Y
            elif self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfRoman:
                if convRoman(self.Tokens[i+fsm.counter]['char'])<=12 and convRoman(self.Tokens[i+fsm.counter]['char'])>0: return Event.M
            return Event.REJECT

        def checkD():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'day', i)
            
            lenOfString = len(str(self.Tokens[i+fsm.counter]['char']))
            if lenOfString<=2:  return Event.D
            else:               return Event.REJECT

        
        def endDMY():
            nonlocal dmy
            dmy=1
            return Event.END
        
        def endYMD():
            nonlocal ymd
            ymd=1
            return Event.END


        routes = [{'currState':States.S,    'event':Event.D,    'newState': States.D,    'action': getToken},
                  {'currState':States.S,    'event':Event.Y,    'newState': States.Y,    'action': getToken},
                  {'currState':States.S,    'event':Event.M,    'newState': States.DMY,  'action': getToken},
                  {'currState':States.S,    'event':None,       'newState': States.REJECT,  'action': Action.reject},

                # ... DD_MM_YYYY ... ---> ... YYYY ...
                # ... DD_DD_MM_YYYY ... ---> ... YYYY ...
                # ... DD_MM_DD_MM_YYYY ... ---> ... YYYY ...
                # ... MM_YYYY .... ---> ... YYYY ...
                # ... MMR_MMR_YYYY .... ---> ... YYYY ...
                  {'currState':States.D,        'event':Event.ACCEPT,   'newState': States.DM,          'action': checkDM},
                  {'currState':States.DM,       'event':Event.D,        'newState': States.D,           'action': getToken},
                  {'currState':States.DM,       'event':Event.Y,        'newState': States.ACCEPT,      'action': endDMY},

                  {'currState':States.DM,       'event':Event.M,        'newState': States.DMY,         'action': getToken},
                  {'currState':States.DMY,      'event':Event.ACCEPT,   'newState': States.DMY,         'action': checkY},

                  {'currState':States.DMY,      'event':Event.D,        'newState': States.D,           'action': getToken},
                  {'currState':States.DMY,      'event':Event.M,        'newState': States.DMY,         'action': getToken},
                  {'currState':States.DMY,      'event':Event.Y,        'newState': States.ACCEPT,      'action': endDMY},

                  {'currState':States.D,        'event':None,   'newState': States.REJECT,      'action': Action.reject},
                  {'currState':States.DM,       'event':None,   'newState': States.REJECT,      'action': Action.reject},
                  {'currState':States.DMY,      'event':None,   'newState': States.REJECT,      'action': Action.reject},

                # ... YYYY_MM_DD ... ---> ... YYYY ...
                  {'currState':States.Y,        'event':Event.ACCEPT,   'newState': States.YM,          'action': checkM},

                  {'currState':States.YM,       'event':Event.M,        'newState': States.YMD,         'action': getToken},
                  {'currState':States.YMD,      'event':Event.ACCEPT,   'newState': States.YMD,         'action': checkD},

                  {'currState':States.YMD,      'event':Event.D,        'newState': States.ACCEPT,      'action': endYMD},

                  {'currState':States.Y,        'event':None,   'newState': States.REJECT,      'action': Action.reject},
                  {'currState':States.YM,       'event':None,   'newState': States.REJECT,      'action': Action.reject},
                  {'currState':States.YMD,      'event':None,   'newState': States.REJECT,      'action': Action.reject},


                  {'currState':States.ACCEPT,   'event':Event.END,      'newState': States.STOP,    'action': None},
                  {'currState':States.REJECT,   'event':Event.REJECT,   'newState': States.STOP,    'action': None}]
        fsm = FSM(routes = routes, action = checkDY, correct=[Event.ACCEPT, Event.D, Event.M, Event.MD, Event.MR, Event.Y, Event.END])
        fsm.run()

        if dmy:     return fsm.counter, fsm.counter+1, 1
        elif ymd:   return 0, fsm.counter+1, 1
        else:       return 0, 1, 0

    def groupDate(self, i=0):
        '''Wyodrębnia rok z formatów takich jak:
        DD-MM-YYYY, YYYY-MM-DD, MM-YYYY'''
        tempTokens = []
        while i < len(self.Tokens):
            token = self.Tokens[i]
            if token['pattern'] == CharToken.seqOfDigit:
                index, przesunięcie, patt = self.fsmGroup2(i, [CharToken.seqOfDigit, CharToken.seqOfRoman])
                tempTokens.append(
                    {'char': int(self.Tokens[i+index]['char']) if patt else self.Tokens[i+index]['char'],
                     'pattern':CharToken.year if patt else self.Tokens[i+index]['pattern']})
                i+=przesunięcie
            
            elif token['pattern'] == CharToken.seqOfRoman:
                index, przesunięcie, patt = self.fsmGroup2(i, [CharToken.seqOfDigit, CharToken.seqOfRoman])
                tempTokens.append(
                    {'char': int(self.Tokens[i+index]['char']) if patt else self.Tokens[i+index]['char'],
                     'pattern':CharToken.year if patt else self.Tokens[i+index]['pattern']})
                i+=przesunięcie
            else:
                tempTokens.append({'char':token['char'], 'pattern':token['pattern']})
                i+=1
        self.Tokens = tempTokens