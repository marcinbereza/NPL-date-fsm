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
                    {'char':''.join([self.Tokens[j]['char'] for j in range(i,i+j)]).replace(r' ', ''),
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
                if re.search(r'^pierwsz[ay]$', token['char']):                          tempTokens.append({'char':'1',  'pattern':CharToken.seqOfDigit})        #pierwsza
                elif re.search(r'^drug[aie]$', token['char']):                          tempTokens.append({'char':'2',  'pattern':CharToken.seqOfDigit})        #druga
                elif re.search(r'^ty[s]\.?$', token['char']):                           tempTokens.append({'char':'tys','pattern':CharToken.thousand})          #tys
                elif re.search(r'^ostatnia$', token['char']):                           tempTokens.append({'char':'4',  'pattern':CharToken.seqOfDigit})        #ost
                elif re.search(r'^ost.ćw.', token['char']):                             tempTokens.append({'char':'4',  'pattern':CharToken.seqOfDigit});tempTokens.append({'char':'ćw', 'pattern':CharToken.ćwiartka})        #ost.ćw
                elif re.search(r'^[pP]ocz\.?([aą]tek)?$|^p\.$', token['char']) :        tempTokens.append({'char':'1',  'pattern':CharToken.seqOfDigit});tempTokens.append({'char':'dekada', 'pattern':CharToken.dekada})
                elif re.search(r'^[kK]o[nń]\.?(iec)?$|^k.$', token['char']) :           tempTokens.append({'char':'10', 'pattern':CharToken.seqOfDigit});tempTokens.append({'char':'dekada', 'pattern':CharToken.dekada})
                elif re.search(r'^[oO]k.?\.?$|^[Oo]koo?[lł]o$|^c\.?$|^[Cc]a\.?$', token['char']):  tempTokens.append({'char':'ok.','pattern':CharToken.okolo})
                elif re.search(r'^[Oo]k\.? ?poł\.$', token['char']):                     tempTokens.append({'char':'ok.','pattern':CharToken.okolo});tempTokens.append({'char': 'poł', 'pattern':CharToken.połowa})
                
                elif re.search(r'^ty[s]\.?[aA]\.?[dDCc]\.?$', token['char']):            tempTokens.append({'char': 'tys.', 'pattern':CharToken.thousand});tempTokens.append({'char': 'p.n.e.', 'pattern':CharToken.before}) #tys.a.c
                elif re.search(r'^ty[s]\.?p\.?n\.?e\.?$', token['char']):                tempTokens.append({'char': 'tys.', 'pattern':CharToken.thousand});tempTokens.append({'char': 'p.n.e.', 'pattern':CharToken.before}) #tys.p.n.e

                elif re.search(r'^[pP]o?o?[lł](ow[ay])?\.?$', token['char']):            tempTokens.append({'char': 'poł', 'pattern':CharToken.połowa})          #połowa
                
                elif re.search(r'^[wr]?.?\.?[aA]\.?[dDCc]\.?$', token['char']):          tempTokens.append({'char': 'p.n.e.', 'pattern':CharToken.before})       #a.c. | a.d.
                elif re.search(r'^[wr]?\.?p.?\.?n\.?e\.?$', token['char']):              tempTokens.append({'char': 'p.n.e.', 'pattern':CharToken.before})       #p.n.e

                elif re.search(r'^[wr]?\.?n\.?e\.?$|^n\.$', token['char']):              tempTokens.append({'char': 'n.e.', 'pattern':CharToken.after})        #n.e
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

                elif re.search(r'^sty(cze[ńn])?|stycznia', token['char']):              tempTokens.append({'char': '01', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^luty|^lutego', token['char']):                        tempTokens.append({'char': '02', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^marzec|^marca', token['char']):                       tempTokens.append({'char': '03', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^kwiecie[ńn]|^kwietnia', token['char']):               tempTokens.append({'char': '04', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^maja?', token['char']):                               tempTokens.append({'char': '05', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^czerwiec|^czerwca|^[Jj]uin', token['char']):          tempTokens.append({'char': '06', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^lipiec|^lipca', token['char']):                       tempTokens.append({'char': '07', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^sier(pie[ńn])?|^sierpnia', token['char']):            tempTokens.append({'char': '08', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^wrzesie[ńn]|września|^aout$',token['char']):          tempTokens.append({'char': '09', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^pa[żzź](dziernik)?a?', token['char']):                tempTokens.append({'char': '10', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^listopada?', token['char']):                          tempTokens.append({'char': '11', 'pattern': CharToken.seqOfDigit})
                elif re.search(r'^grudzie[ńn]|^grudnia', token['char']):                tempTokens.append({'char': '12', 'pattern': CharToken.seqOfDigit})

                elif re.search(r'^wojn[aye]', token['char']):                           tempTokens.append({'char': token['char'], 'pattern': CharToken.wojna})
                elif re.search(r'^w\.?(iek)?u?$', token['char']):                       tempTokens.append({'char': 'w.', 'pattern':CharToken.wiek})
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



    def fsmGroup3(self, i, pattern):
        test = False
        dcpr, dcprp, pr, prp, lddr, ldldr, ddrp = 0, 0, 0, 0, 0, 0, 0
        def getToken():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'get', i)

            if i+fsm.counter<len(self.Tokens)-1 and self.Tokens[i+fsm.counter]['pattern'] in pattern:
                return Event.ACCEPT
            return Event.REJECT
        
        def checkDPL():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'liczba/połowa/lata', i)

            pattern = self.Tokens[i+fsm.counter]['pattern']
            if pattern==CharToken.połowa:                                   return Event.POL
            elif pattern in [CharToken.seqOfDigit, CharToken.seqOfRoman]:   return Event.DIGIT
            elif pattern in [CharToken.lata]:                               return Event.LATA
            elif pattern in [CharToken.okolo]:                              return Event.OKOLO
            return Event.REJECT

        def checkPC():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'poł/ćw', i)

            number=''
            if self.Tokens[i+fsm.counter-1]['pattern']==CharToken.seqOfDigit:   number = int(self.Tokens[i+fsm.counter-1]['char'])
            elif self.Tokens[i+fsm.counter-1]['pattern']==CharToken.seqOfRoman: number = convRoman(self.Tokens[i+fsm.counter-1]['char'])
            
            pattern = self.Tokens[i+fsm.counter]['pattern']

            if pattern==CharToken.połowa and (number in [1,2] or self.Tokens[i+fsm.counter-1]['pattern']==CharToken.okolo):             return Event.POL
            elif pattern==CharToken.ćwiartka and number in [1,2,3,4] and fsm.counter==1:   return Event.CW
            elif pattern==CharToken.ćwiartka and number in [1,2,3,4] and fsm.counter==2 and int(self.Tokens[i+fsm.counter-2]['char']) in [1,2,3,4]:  return Event.CW
            elif pattern==CharToken.tercja and number in [1,2,3]:                                                                       return Event.TER

            elif pattern==CharToken.lata and \
              self.Tokens[i+fsm.counter-1]['pattern']==CharToken.seqOfDigit and\
              int(self.Tokens[i+fsm.counter-1]['char'])%10==0 and \
              len(str(self.Tokens[i+fsm.counter-1]['char']))==2:        return Event.LATA
            
            elif pattern==CharToken.seqOfDigit and \
              self.Tokens[i+fsm.counter-1]['pattern']==CharToken.seqOfDigit and \
              ((int(self.Tokens[i+fsm.counter-1]['char'])%10==0 and \
              len(str(self.Tokens[i+fsm.counter-1]['char']))==2) or \
              (i+fsm.counter+1<len(self.Tokens) and self.Tokens[i+fsm.counter+1]['pattern']==CharToken.ćwiartka)):
              return Event.DIGIT
            
            elif pattern==CharToken.wojna and number in [1,2]:          return Event.W
            elif pattern==CharToken.dekada and \
                number in [x for x in range(1,11)]:                     return Event.DEK
              
            return Event.REJECT

        def checkR():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'wiek/rok', i)

            if self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfRoman or \
              (self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfDigit and \
              len(str(self.Tokens[i+fsm.counter]['char']))==4 and \
              str(self.Tokens[i+fsm.counter]['char'])[-2:]=='00'):
                return Event.R
            return Event.REJECT
        
        def checkLDR():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'lata_digit_rome', i)

            if self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfRoman or \
              (self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfDigit and \
              len(str(self.Tokens[i+fsm.counter]['char']))==4 and \
              str(self.Tokens[i+fsm.counter]['char'])[-2:]=='00'):
                return Event.R
            
            elif self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfDigit and \
              int(self.Tokens[i+fsm.counter]['char'])%10==0 and \
              len(str(self.Tokens[i+fsm.counter]['char']))==2:
                return Event.LD
            
            elif self.Tokens[i+fsm.counter]['pattern']==CharToken.lata: return Event.LATA
            
            return Event.REJECT
        
        def checkLD():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'lata_90*', i)
            if self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfDigit and (int(self.Tokens[i+fsm.counter]['char'])%10==0 or int(self.Tokens[i+fsm.counter]['char'])<10): return Event.LD
            return Event.REJECT
        
        def getNumber():
            if self.Tokens[i+fsm.counter-2]['pattern']==CharToken.seqOfDigit:   return int(self.Tokens[i+fsm.counter-2]['char'])
            elif self.Tokens[i+fsm.counter-2]['pattern']==CharToken.seqOfRoman: return convRoman(self.Tokens[i+fsm.counter-2]['char'])
            return 0
        
        def getWiek():
            if self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfRoman: return convRoman(self.Tokens[i+fsm.counter]['char'])*100
            elif self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfDigit and len(str(self.Tokens[i+fsm.counter]['char']))==4 and str(self.Tokens[i+fsm.counter]['char'])[-2:]=='00': return int(self.Tokens[i+fsm.counter]['char'])
            return 0

        def endDPR():
            nonlocal dcpr; dcpr=1
            wiek = getWiek()
            number = getNumber()
     
            self.Tokens[i+fsm.counter-1]['char'] = wiek-(50*(3-number))+1;     self.Tokens[i+fsm.counter]['char'] = wiek-(50*(2-number))
            return Event.END
        
        def endDPRP():
            nonlocal dcprp; dcprp=1
            wiek = getWiek()
            number = getNumber()

            if number==1:   self.Tokens[i+fsm.counter-1]['char'] = -wiek+50;    self.Tokens[i+fsm.counter]['char'] = -wiek+99
            elif number==2: self.Tokens[i+fsm.counter-1]['char'] = -wiek;       self.Tokens[i+fsm.counter]['char'] = -wiek+49
            return Event.END

        def endDCR():
            nonlocal dcpr; dcpr=1
            wiek = getWiek()
            number = getNumber()
                                                                
            self.Tokens[i+fsm.counter-1]['char'] = wiek-(25*(5-number))+1;  self.Tokens[i+fsm.counter]['char'] = wiek-(25*(4-number))
            return Event.END
        
        def endDCRP():
            nonlocal dcprp; dcprp=1
            wiek = getWiek()
            number = getNumber()

            self.Tokens[i+fsm.counter-1]['char'] = -wiek+(25*(number-1));   self.Tokens[i+fsm.counter]['char'] = -wiek+(25*number)-1
            return Event.END
        
        def endDDCR():
            nonlocal lddr; lddr = 1
            wiek = getWiek()

            if self.Tokens[i+fsm.counter-3]['pattern']==CharToken.seqOfDigit:   cw1 = int(self.Tokens[i+fsm.counter-3]['char'])
            elif self.Tokens[i+fsm.counter-3]['pattern']==CharToken.seqOfRoman: cw1 = convRoman(self.Tokens[i+fsm.counter-3]['char'])

            if self.Tokens[i+fsm.counter-2]['pattern']==CharToken.seqOfDigit:   cw2 = int(self.Tokens[i+fsm.counter-2]['char'])
            elif self.Tokens[i+fsm.counter-2]['pattern']==CharToken.seqOfRoman: cw2 = convRoman(self.Tokens[i+fsm.counter-2]['char'])

            self.Tokens[i+fsm.counter-1]['char'] = wiek-(25*(5-cw1))+1
            self.Tokens[i+fsm.counter]['char'] = wiek-(25*(4-cw2))
            return Event.END
        
        def endDDCRP():
            nonlocal ldldr; ldldr = 1
            wiek = getWiek()-100

            if self.Tokens[i+fsm.counter-3]['pattern']==CharToken.seqOfDigit:   cw1 = int(self.Tokens[i+fsm.counter-3]['char'])
            elif self.Tokens[i+fsm.counter-3]['pattern']==CharToken.seqOfRoman: cw1 = convRoman(self.Tokens[i+fsm.counter-3]['char'])

            if self.Tokens[i+fsm.counter-2]['pattern']==CharToken.seqOfDigit:   cw2 = int(self.Tokens[i+fsm.counter-2]['char'])
            elif self.Tokens[i+fsm.counter-2]['pattern']==CharToken.seqOfRoman: cw2 = convRoman(self.Tokens[i+fsm.counter-2]['char'])

            self.Tokens[i+fsm.counter]['char'] = -wiek+(25*(cw1-1))
            self.Tokens[i+fsm.counter+1]['char'] = -wiek+(25*cw2)-1
            return Event.END

        def endPR():
            nonlocal pr; pr = 1
            wiek = getWiek()
            self.Tokens[i+fsm.counter-1]['char'] = wiek-50
            self.Tokens[i+fsm.counter]['char'] = wiek-50
            return Event.END
        
        def endPRP():
            nonlocal prp; prp = 1
            wiek = getWiek()
            self.Tokens[i+fsm.counter-1]['char'] = -wiek+50
            self.Tokens[i+fsm.counter]['char'] = -wiek+50
            return Event.END
        
        def endOPR():
            nonlocal dcpr; dcpr = 1
            wiek = getWiek()
            self.Tokens[i+fsm.counter-1]['char'] = wiek-50-4
            self.Tokens[i+fsm.counter]['char'] = wiek-50+5
            return Event.END
        
        def endOPRP():
            nonlocal dcpr; dcpr = 1
            wiek = getWiek()
            self.Tokens[i+fsm.counter-1]['char'] = -wiek+50+4
            self.Tokens[i+fsm.counter]['char'] = -wiek+50-5
            return Event.END

        
        def checkPNE():
            if i+fsm.counter+1<len(self.Tokens) and self.Tokens[i+fsm.counter+1]['pattern'] in [CharToken.before]: return Event.BEFORE
            return Event.END
        
        def endLDR():
            nonlocal dcpr; dcpr = 1
            wiek = getWiek()-100
            lata = int(self.Tokens[i+fsm.counter-1]['char']) if len(str((self.Tokens[i+fsm.counter-1]['char'])))==2 else int(self.Tokens[i+fsm.counter-1]['char'])*10
            self.Tokens[i+fsm.counter-1]['char'] = wiek+lata
            self.Tokens[i+fsm.counter]['char'] = wiek+lata+9
            return Event.END
        
        def endLDDR():
            nonlocal lddr; lddr = 1
            wiek = getWiek()-100
            lata1 = int(self.Tokens[i+fsm.counter-2]['char'])
            lata2 = int(self.Tokens[i+fsm.counter-1]['char'])
            self.Tokens[i+fsm.counter-1]['char'] = wiek+lata1
            self.Tokens[i+fsm.counter]['char'] = wiek+lata2+9
            return Event.END
        
        def endDTR():
            nonlocal dcpr; dcpr=1
            wiek = getWiek()
            number = getNumber()

            if number==1:   self.Tokens[i+fsm.counter-1]['char'] = wiek-99;     self.Tokens[i+fsm.counter]['char'] = wiek-67
            elif number==2: self.Tokens[i+fsm.counter-1]['char'] = wiek-66;     self.Tokens[i+fsm.counter]['char'] = wiek-34
            elif number==3: self.Tokens[i+fsm.counter-1]['char'] = wiek-33;     self.Tokens[i+fsm.counter]['char'] = wiek
            return Event.END
        
        def endLDLDR():
            nonlocal ldldr; ldldr = 1
            wiek = getWiek()-100
            lata1 = int(self.Tokens[i+fsm.counter-3]['char'])
            lata2 = int(self.Tokens[i+fsm.counter-1]['char'])
            self.Tokens[i+fsm.counter-1]['char'] = wiek+lata1
            self.Tokens[i+fsm.counter]['char'] = wiek+lata2+9
            return Event.END
        
        def endDLR():
            nonlocal dcpr; dcpr = 1
            wiek = getWiek()-100
            lata = int(self.Tokens[i+fsm.counter-2]['char'])
            self.Tokens[i+fsm.counter-1]['char'] = wiek+lata
            self.Tokens[i+fsm.counter]['char'] = wiek+lata+9
            return Event.END
        
        def endDDLR():
            nonlocal lddr; lddr = 1
            wiek = getWiek()-100
            lata1 = int(self.Tokens[i+fsm.counter-3]['char'])
            lata2 = int(self.Tokens[i+fsm.counter-2]['char'])
            self.Tokens[i+fsm.counter-1]['char'] = wiek+lata1
            self.Tokens[i+fsm.counter]['char'] = wiek+lata2+9
            return Event.END
        
        
        def endDPLDR():
            nonlocal ldldr; ldldr = 1
            wiek = getWiek()-100
            if self.Tokens[i+fsm.counter-4]['pattern']==CharToken.seqOfDigit:   number=int(self.Tokens[i+fsm.counter-4]['char'])
            elif self.Tokens[i+fsm.counter-4]['pattern']==CharToken.seqOfRoman: number=convRoman(self.Tokens[i+fsm.counter-4]['char'])

            lata = int(self.Tokens[i+fsm.counter-1]['char'])
            self.Tokens[i+fsm.counter-1]['char'] = wiek+lata+(5*(number-1))
            self.Tokens[i+fsm.counter]['char'] = wiek+lata+(5 if number==1 else 9)
            return Event.END
        
        def endW():
            nonlocal pr; pr=1
            if self.Tokens[i+fsm.counter-1]['char']=='I':   self.Tokens[i+fsm.counter-1]['char'] = 1914;    self.Tokens[i+fsm.counter]['char'] = 1918
            elif self.Tokens[i+fsm.counter-1]['char']=='II':self.Tokens[i+fsm.counter-1]['char'] = 1939;    self.Tokens[i+fsm.counter]['char'] = 1945
            return Event.END
        
        def endDek():
            nonlocal dcpr; dcpr = 1
            wiek = getWiek()-100
            lata = int(self.Tokens[i+fsm.counter-2]['char'])*10
            self.Tokens[i+fsm.counter-1]['char'] = wiek+lata-9
            self.Tokens[i+fsm.counter]['char'] = wiek+lata
            return Event.END
        
        def endDekP():
            nonlocal ddrp; ddrp=1
            wiek = getWiek()-100
            lata = int(self.Tokens[i+fsm.counter-2]['char'])*10
            self.Tokens[i+fsm.counter-1]['char'] = -wiek-lata
            self.Tokens[i+fsm.counter]['char'] = -wiek-lata+9
            return Event.END

        routes = [{'currState':States.S,    'event':Event.DIGIT,    'newState': States.DIGIT,   'action': getToken},
                  {'currState':States.S,    'event':Event.POL,      'newState': States.POL,     'action': getToken},
                  {'currState':States.S,    'event':Event.LATA,     'newState': States.LATA,    'action': getToken},
                  {'currState':States.S,    'event':Event.OKOLO,    'newState': States.OKOLO,   'action': getToken},
                  {'currState':States.S,    'event':None,           'newState': States.REJECT,  'action': Action.reject},
                  
                  {'currState':States.DIGIT,    'event':Event.ACCEPT,   'newState': States.DIGIT,   'action': checkPC},
                  {'currState':States.DIGIT,    'event':None,           'newState': States.REJECT,  'action': Action.reject},


                # I wojna✅
                  {'currState':States.DIGIT,    'event':Event.W,        'newState': States.ACCEPT,  'action': endW},

                # 2 dekada XX ---> 1920 - 1929✅
                # 1 dekada X p.n.e ---> -901 - -910
                  {'currState':States.DIGIT,    'event':Event.DEK,      'newState': States.DDEK,    'action': getToken},
                  {'currState':States.DDEK,     'event':Event.ACCEPT,   'newState': States.DDEK,    'action': checkR},
                  {'currState':States.DDEK,     'event':Event.R,        'newState': States.DDEK,    'action': checkPNE},
                  {'currState':States.DDEK,     'event':Event.END,      'newState': States.ACCEPT,  'action': endDek},
                  {'currState':States.DDEK,     'event':Event.BEFORE,   'newState': States.ACCEPT,  'action': endDekP},

                  {'currState':States.DDEK,     'event':None,   'newState': States.REJECT,  'action': Action.reject},

                # 1_POL_XII ---> 1101 - 1150✅
                # 2_POL_XII ---> 1151 - 1200✅
                  {'currState':States.DIGIT,    'event':Event.POL,      'newState': States.DP,      'action': getToken},
                  {'currState':States.DP,       'event':Event.ACCEPT,   'newState': States.DPR,     'action': checkLDR},

                  {'currState':States.DPR,      'event':Event.R,        'newState': States.DPR,     'action': checkPNE},
                  {'currState':States.DPR,      'event':Event.END,      'newState': States.ACCEPT,  'action': endDPR},
                  {'currState':States.DPR,      'event':Event.BEFORE,   'newState': States.ACCEPT,  'action': endDPRP},

                  {'currState':States.DP,       'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DPR,      'event':None,   'newState': States.REJECT,  'action': Action.reject},


                # 1_POL_LAT_30_XX ---> 1930 - 1935✅
                  {'currState':States.DPR,      'event':Event.LATA,     'newState': States.DPL,     'action': getToken},
                  {'currState':States.DPL,      'event':Event.ACCEPT,   'newState': States.DPLD,    'action': checkLD},
                  {'currState':States.DPLD,     'event':Event.LD,       'newState': States.DPLD,    'action': getToken},
                  {'currState':States.DPLD,     'event':Event.ACCEPT,   'newState': States.DPLDR,   'action': checkR},
                  {'currState':States.DPLDR,    'event':Event.R,        'newState': States.ACCEPT,  'action': endDPLDR},

                  {'currState':States.DPL,      'event':None,   'newState': States.REJECT,     'action': Action.reject},
                  {'currState':States.DPLD,     'event':None,   'newState': States.REJECT,     'action': Action.reject},
                  {'currState':States.DPLDR,    'event':None,   'newState': States.REJECT,     'action': Action.reject},

                # I_ĆW_XII ---> 1101 - 1025✅
                  {'currState':States.DIGIT,    'event':Event.CW,       'newState': States.DC,      'action': getToken},
                  {'currState':States.DC,       'event':Event.ACCEPT,   'newState': States.DCR,     'action': checkR},

                  {'currState':States.DCR,      'event':Event.R,        'newState': States.DCR,     'action': checkPNE},
                  {'currState':States.DCR,      'event':Event.END,      'newState': States.ACCEPT,  'action': endDCR},
                  {'currState':States.DCR,      'event':Event.BEFORE,   'newState': States.ACCEPT,  'action': endDCRP},

                  {'currState':States.DC,       'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DCR,      'event':None,   'newState': States.REJECT,  'action': Action.reject},


                # 20 lata XX ---> 1920 - 1929✅
                  {'currState':States.DIGIT,    'event':Event.LATA,     'newState': States.DL,      'action': getToken},
                  {'currState':States.DL,       'event':Event.ACCEPT,   'newState': States.DLR,     'action': checkR},
                  {'currState':States.DLR,      'event':Event.R,        'newState': States.ACCEPT,  'action': endDLR},

                  {'currState':States.DL,       'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DLR,      'event':None,   'newState': States.REJECT,  'action': Action.reject},


                # 20 40 lata XX ---> 1920 - 1949✅
                  {'currState':States.DIGIT,    'event':Event.DIGIT,    'newState': States.DD,      'action': getToken},
                  {'currState':States.DD,       'event':Event.ACCEPT,   'newState': States.DDL,     'action': checkPC},
                  {'currState':States.DDL,      'event':Event.LATA,     'newState': States.DDL,     'action': getToken},
                  {'currState':States.DDL,      'event':Event.ACCEPT,   'newState': States.DDLR,    'action': checkR},
                  {'currState':States.DDLR,     'event':Event.R,        'newState': States.ACCEPT,  'action': endDDLR},

                  {'currState':States.DD,       'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DDL,      'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DDLR,     'event':None,   'newState': States.REJECT,  'action': Action.reject},


                # 3 4 ćw XI ---> 851 - 900✅
                # 3 4 ćw V p.n.e. ---> -550 - 500✅
                  {'currState':States.DDL,      'event':Event.CW,       'newState': States.DDC,     'action': getToken},
                  {'currState':States.DDC,      'event':Event.ACCEPT,   'newState': States.DDCR,    'action': checkR},
                  {'currState':States.DDCR,     'event':Event.R,        'newState': States.DDCR,    'action': checkPNE},
                  {'currState':States.DDCR,     'event':Event.END,      'newState': States.ACCEPT,  'action': endDDCR},
                  {'currState':States.DDCR,     'event':Event.BEFORE,   'newState': States.ACCEPT,  'action': endDDCRP},

                  {'currState':States.DDC,      'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DDCR,     'event':None,   'newState': States.REJECT,  'action': Action.reject},


                # I Tercja XX --->✅
                  {'currState':States.DIGIT,    'event':Event.TER,      'newState': States.DT,      'action': getToken},
                  {'currState':States.DT,       'event':Event.ACCEPT,   'newState': States.DTR,     'action': checkR},
                  {'currState':States.DTR,      'event':Event.R,        'newState': States.ACCEPT,  'action': endDTR},

                  {'currState':States.DT,       'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DTR,      'event':None,   'newState': States.REJECT,  'action': Action.reject},


                # POL_XX ---> 1950 - 1950✅
                  {'currState':States.POL,      'event':Event.ACCEPT,   'newState': States.PR,      'action': checkR},
                  {'currState':States.PR,       'event':Event.R,        'newState': States.PR,      'action': checkPNE},
                  {'currState':States.PR,       'event':Event.END,      'newState': States.ACCEPT,  'action': endPR},
                  {'currState':States.PR,       'event':Event.BEFORE,   'newState': States.ACCEPT,  'action': endPRP},

                  {'currState':States.POL,      'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.PR,       'event':None,   'newState': States.REJECT,  'action': Action.reject},

                # okolo połowa XX ---> 1946 - 1955✅
                  {'currState':States.OKOLO,    'event':Event.ACCEPT,   'newState': States.OP,      'action': checkPC},
                  {'currState':States.OP,       'event':Event.POL,      'newState': States.OP,      'action': getToken},
                  {'currState':States.OP,       'event':Event.ACCEPT,   'newState': States.OPR,     'action': checkR},
                  {'currState':States.OPR,      'event':Event.R,        'newState': States.OPR,     'action': checkPNE},
                  {'currState':States.OPR,      'event':Event.END,      'newState': States.ACCEPT,  'action': endOPR},
                  {'currState':States.OPR,      'event':Event.BEFORE,   'newState': States.ACCEPT,  'action': endOPRP},

                  {'currState':States.OKOLO,    'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.OP,       'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.OPR,      'event':None,   'newState': States.REJECT,  'action': Action.reject},


                # LATA 50 XX ---> 1950 - 1959✅
                  {'currState':States.LATA,     'event':Event.ACCEPT,   'newState': States.LATA,    'action': checkLD},
                  {'currState':States.LATA,     'event':Event.LD,       'newState': States.LD,      'action': getToken},        
                  {'currState':States.LD,       'event':Event.ACCEPT,   'newState': States.LD,      'action': checkLDR},

                  {'currState':States.LD,       'event':Event.R,        'newState': States.ACCEPT,  'action': endLDR},

                # LATA 50 60 XX ---> 1950 - 1969✅
                  {'currState':States.LD,       'event':Event.LD,       'newState': States.LDD,     'action': getToken},
                  {'currState':States.LDD,      'event':Event.ACCEPT,   'newState': States.LDD,     'action': checkR},
                  {'currState':States.LDD,      'event':Event.R,        'newState': States.ACCEPT,  'action': endLDDR},

                  {'currState':States.LATA,     'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.LD,       'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.LDD,      'event':None,   'newState': States.REJECT,  'action': Action.reject},

                # LATA 50 LATA 70 XX ---> 1950 - 1979✅
                  {'currState':States.LD,       'event':Event.LATA,     'newState': States.LDL,     'action': getToken},
                  {'currState':States.LDL,      'event':Event.ACCEPT,   'newState': States.LDL,     'action': checkLD},
                  {'currState':States.LDL,      'event':Event.LD,       'newState': States.LDLD,    'action': getToken},
                  {'currState':States.LDLD,     'event':Event.ACCEPT,   'newState': States.LDLD,    'action': checkR},
                  {'currState':States.LDLD,     'event':Event.R,        'newState': States.ACCEPT,  'action': endLDLDR},

                  {'currState':States.LDL,      'event':None,   'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.LDLD,     'event':None,   'newState': States.REJECT,  'action': Action.reject},


                  {'currState':States.ACCEPT,   'event':Event.END,      'newState': States.STOP,    'action': None},
                  {'currState':States.REJECT,   'event':Event.REJECT,   'newState': States.STOP,    'action': None}]
        

        fsm = FSM(routes = routes, action = checkDPL, correct=[Event.ACCEPT, Event.POL, Event.CW, Event.R, Event.DIGIT, Event.END, Event.BEFORE, Event.LD, Event.LATA, Event.TER, Event.LDL, Event.W, Event.DEK, Event.OKOLO])
        fsm.run()

        if dcpr:    return 1, fsm.counter+1, 1
        elif dcprp: return 1, fsm.counter+2, 1
        elif lddr:  return 2, fsm.counter+1, 1
        elif ldldr: return 3, fsm.counter+1, 1
        elif pr:    return 0, fsm.counter+1, 1
        elif prp:   return 0, fsm.counter+2, 1
        elif ddrp:  return 1, fsm.counter+2, 1
        return 0, 1, 0

    def połowa_ćwiartka(self, i=0):
        '''Obsługuje zamiane wielu formatów np.:\n
        2 dekada XX ---> 1920 - 1929 | 1_POL_LAT_30_XX ---> 1930 - 1935 | LATA 50 LATA 70 XX ---> 1950 - 1979.
        '''
        tempTokens = []
        while i < len(self.Tokens):
            token = self.Tokens[i]
            if token['pattern'] in [CharToken.seqOfDigit, CharToken.seqOfRoman, CharToken.połowa, CharToken.lata, CharToken.okolo]:
                index, przesunięcie, wiek = self.fsmGroup3(i, [CharToken.połowa, CharToken.ćwiartka, CharToken.lata, CharToken.tercja, CharToken.dekada, CharToken.wojna, CharToken.seqOfRoman, CharToken.seqOfDigit, CharToken.okolo])
                if wiek:
                    tempTokens.append(
                        {'char': self.Tokens[i+index]['char'],
                        'pattern':CharToken.year})
                    tempTokens.append(
                        {'char': self.Tokens[i+index+1]['char'],
                        'pattern':CharToken.year})
                elif self.Tokens[i+index]['pattern'] in [CharToken.połowa, CharToken.ćwiartka, CharToken.lata, CharToken.tercja, CharToken.dekada, CharToken.wojna]: None
                else:
                    tempTokens.append(
                        {'char': self.Tokens[i+index]['char'],
                        'pattern':self.Tokens[i+index]['pattern']})
                i+=przesunięcie
            elif token['pattern'] in [CharToken.połowa, CharToken.ćwiartka, CharToken.lata, CharToken.tercja, CharToken.dekada, CharToken.wojna]: i+=1
            else:
                tempTokens.append({'char':token['char'], 'pattern':token['pattern']})
                i+=1
        self.Tokens = tempTokens



    def fsmGroup5(self, i, pattern):
        rom1, rom2 = 0, 0

        def getToken():
            if i+fsm.counter<len(self.Tokens)-1 and self.Tokens[i+fsm.counter]['pattern'] in pattern: return Event.ACCEPT
            return Event.REJECT
        
        def checkEND():
            if i+fsm.counter<len(self.Tokens)-2 and self.Tokens[i+fsm.counter+2]['pattern'] in CharToken.before:
                return Event.Y
            elif i+fsm.counter<len(self.Tokens)-1 and self.Tokens[i+fsm.counter+1]['pattern'] in CharToken.before:
                return Event.M
            elif i+fsm.counter<len(self.Tokens)-1 and self.Tokens[i+fsm.counter+1]['pattern'] in pattern and \
                convRoman(self.Tokens[i+fsm.counter]['char'])<=convRoman(self.Tokens[i+fsm.counter+1]['char']):
                return Event.D
            return Event.END
        
        def endR():
            nonlocal rom1; rom1=1
            self.Tokens[i+fsm.counter]['char'] = convRoman(self.Tokens[i+fsm.counter]['char'])*100
            return Event.END
        
        def endRP():
            nonlocal rom2; rom2=2
            self.Tokens[i+fsm.counter]['char'] = -convRoman(self.Tokens[i+fsm.counter]['char'])*100
            return Event.END
        
        def endRR():
            nonlocal rom1; rom1=3
            self.Tokens[i+fsm.counter-1]['char'] = convRoman(self.Tokens[i+fsm.counter-1]['char'])*100
            self.Tokens[i+fsm.counter]['char'] = convRoman(self.Tokens[i+fsm.counter]['char'])*100
            return Event.END
        
        def endRRP():
            nonlocal rom2; rom2=4
            small = convRoman(self.Tokens[i+fsm.counter-1]['char'])*100
            bigger = convRoman(self.Tokens[i+fsm.counter]['char'])*100

            small2 = small if small<bigger else bigger
            bigger2= bigger if small<=bigger else small

            self.Tokens[i+fsm.counter-1]['char'] = -bigger2
            self.Tokens[i+fsm.counter]['char'] = -small2
            return Event.END

            
        # XX ---> 1901 - 2000
        routes = [{'currState':States.S,    'event':Event.END,      'newState': States.ACCEPT,  'action': endR},
                  {'currState':States.S,    'event':Event.M,        'newState': States.ACCEPT,  'action': endRP},
                  {'currState':States.S,    'event':Event.D,        'newState': States.D,       'action': getToken},
                  {'currState':States.S,    'event':Event.Y,        'newState': States.DD,      'action': getToken},

                  {'currState':States.D,    'event':Event.ACCEPT,   'newState': States.ACCEPT,  'action': endRR},
                  {'currState':States.DD,   'event':Event.ACCEPT,   'newState': States.ACCEPT,  'action': endRRP},


                  {'currState':States.ACCEPT,   'event':Event.END,      'newState': States.STOP,    'action': None},
                  {'currState':States.REJECT,   'event':Event.REJECT,   'newState': States.STOP,    'action': None}]
        
        fsm = FSM(routes = routes, action = checkEND, correct=[Event.ACCEPT, Event.END, Event.D, Event.Y, Event.M])
        fsm.run()

        if rom1:    return 0, fsm.counter+1, rom1
        elif rom2:  return 0, fsm.counter+2, rom2
        return 0, fsm.counter+1, 0

    def roman(self, i=0):
        'Zamienia rzymskie wieki na arabskie lata z rozróżnieniem na n.e oraz p.n.e.'
        tempTokens = []
        while i < len(self.Tokens):
            token = self.Tokens[i]
            if token['pattern'] in [CharToken.seqOfRoman]:
                index, przesunięcie, wiek = self.fsmGroup5(i, [CharToken.seqOfRoman])
                if wiek==1:
                    tempTokens.append({'char': self.Tokens[i+index]['char']-99, 'pattern':CharToken.year})
                    tempTokens.append({'char': self.Tokens[i+index]['char'],    'pattern':CharToken.year})
                elif wiek==2:
                    tempTokens.append({'char': self.Tokens[i+index]['char'],    'pattern':CharToken.year})
                    tempTokens.append({'char': self.Tokens[i+index]['char']+99, 'pattern':CharToken.year})
                elif wiek==3:
                    tempTokens.append({'char': self.Tokens[i+index]['char']-99, 'pattern':CharToken.year})
                    tempTokens.append({'char': self.Tokens[i+index+1]['char'],  'pattern':CharToken.year})
                elif wiek==4:
                    tempTokens.append({'char': self.Tokens[i+index]['char'],    'pattern':CharToken.year})
                    tempTokens.append({'char': self.Tokens[i+index+1]['char']+99,'pattern':CharToken.year})
                else:
                    tempTokens.append(
                        {'char': self.Tokens[i+index]['char'],
                        'pattern':self.Tokens[i+index]['pattern']})
                i+=przesunięcie
            else:
                tempTokens.append({'char':token['char'], 'pattern':token['pattern']})
                i+=1
        self.Tokens = tempTokens


    def remZero(self):
        [self.Tokens.remove({'char': '0', 'pattern': CharToken.seqOfDigit}) if token['char']=='0' and len(self.Tokens)>1 else None for token in self.Tokens]


    def ok(self, i=0):
        '''Obsługuje fragment "około" i odpowiednio wydłuża zakres daty.'''
        tempTokens = []
        while i < len(self.Tokens):
            token = self.Tokens[i]
            if token['pattern'] in [CharToken.seqOfDigit, CharToken.okolo]:
                index, przesunięcie, year = self.fsmGroup7(i, [CharToken.seqOfDigit, CharToken.okolo, CharToken.before])
                if year:
                    tempTokens.append({'char': int(self.Tokens[i+index]['char']), 'pattern': CharToken.year})
                    tempTokens.append({'char': int(self.Tokens[i+index+1]['char']), 'pattern': CharToken.year})
                elif token['pattern'] != CharToken.okolo:
                    tempTokens.append(self.Tokens[i+index])
                i+=przesunięcie
            else:
                tempTokens.append(token)
                i+=1
        self.Tokens = tempTokens

    def fsmGroup7(self, i, pattern):
        test = False
        do, dop = 0, 0
        def getToken():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'get', i)

            if i+fsm.counter<len(self.Tokens)-1 and self.Tokens[i+fsm.counter]['pattern'] in pattern: return Event.ACCEPT
            return Event.REJECT
        
        def checkOS():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'digit/około', i)
            pattern = self.Tokens[i+fsm.counter]['pattern']
            if pattern==CharToken.seqOfDigit:   return Event.DIGIT
            elif pattern==CharToken.okolo:      return Event.OKOLO
            return Event.REJECT
        
        def checkPNE():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'before/end/reject', i)
            if i+fsm.counter+1<len(self.Tokens) and self.Tokens[i+fsm.counter+1]['pattern'] in [CharToken.before]: return Event.BEFORE
            elif i+fsm.counter==len(self.Tokens)-1 or (i+fsm.counter+1<len(self.Tokens) and self.Tokens[i+fsm.counter+1]['pattern'] not in [CharToken.seqOfDigit, CharToken.okolo]): return Event.END
            return Event.REJECT
        
        def endDO():
            nonlocal do; do=1
            num = int(self.Tokens[i+fsm.counter-1]['char'])
            self.Tokens[i+fsm.counter-1]['char'] = num-4
            self.Tokens[i+fsm.counter]['char'] = num+5
            return Event.END
        
        def endOD():
            nonlocal do; do=1
            num = int(self.Tokens[i+fsm.counter]['char'])
            self.Tokens[i+fsm.counter-1]['char'] = num-4
            self.Tokens[i+fsm.counter]['char'] = num+5
            return Event.END
        
        def endDOP():
            nonlocal dop; dop=1
            num = -int(self.Tokens[i+fsm.counter-1]['char'])
            self.Tokens[i+fsm.counter-1]['char'] = num-5
            self.Tokens[i+fsm.counter]['char'] = num+4
            return Event.END
        
        def endODP():
            nonlocal dop; dop=1
            num = -int(self.Tokens[i+fsm.counter]['char'])
            self.Tokens[i+fsm.counter-1]['char'] = num-5
            self.Tokens[i+fsm.counter]['char'] = num+4
            return Event.END

        routes = [{'currState':States.S,        'event':Event.DIGIT,    'newState': States.DIGIT,   'action': getToken},
                  {'currState':States.DIGIT,    'event':Event.ACCEPT,   'newState': States.DO,      'action': checkOS},
                  {'currState':States.DO,       'event':Event.OKOLO,    'newState': States.DO,      'action': checkPNE},
                  {'currState':States.DO,       'event':Event.END,      'newState': States.ACCEPT,  'action': endDO},
                  {'currState':States.DO,       'event':Event.BEFORE,   'newState': States.ACCEPT,  'action': endDOP},
                  {'currState':States.DO,       'event':Event.DIGIT,    'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DO,       'event':None,           'newState': States.REJECT,  'action': Action.reject},

                  {'currState':States.S,        'event':Event.OKOLO,    'newState': States.OKOLO,   'action': getToken},
                  {'currState':States.OKOLO,    'event':Event.ACCEPT,   'newState': States.OD,      'action': checkOS},
                  {'currState':States.OD,       'event':Event.DIGIT,    'newState': States.OD,      'action': checkPNE},
                  {'currState':States.OD,       'event':Event.END,      'newState': States.ACCEPT,  'action': endOD},
                  {'currState':States.OD,       'event':Event.BEFORE,   'newState': States.ACCEPT,  'action': endODP},
                  {'currState':States.OD,       'event':Event.OKOLO,    'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.OD,       'event':None,           'newState': States.REJECT,  'action': Action.reject},

                  {'currState':States.S,    'event':None,           'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.DIGIT,'event':None,           'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.OKOLO,'event':None,           'newState': States.REJECT,  'action': Action.reject},
                  
                  {'currState':States.ACCEPT,   'event':Event.END,      'newState': States.STOP,    'action': None},
                  {'currState':States.REJECT,   'event':Event.REJECT,   'newState': States.STOP,    'action': None}]

        fsm = FSM(routes = routes, action = checkOS, correct=[Event.ACCEPT, Event.END, Event.OKOLO, Event.DIGIT, Event.BEFORE])
        fsm.run()

        if do:  return 0, fsm.counter+1, 1
        if dop: return 0, fsm.counter+2, 1
        return 0, 1, 0


    def years(self, i=0):
        'Z krótkiego formatu zapisu dat: 1945-54 rozszerza zapis na: 1945-1954.'
        tempTokens = []
        while i < len(self.Tokens):
            token = self.Tokens[i]
            if token['pattern'] in [CharToken.seqOfDigit]:
                index, przesunięcie, year = self.fsmGroup6(i, [CharToken.seqOfDigit])
                if year:
                    tempTokens.append({'char': int(self.Tokens[i+index]['char']), 'pattern': CharToken.year})
                    tempTokens.append({'char': int(self.Tokens[i+index+1]['char']), 'pattern': CharToken.year})
                else:
                    tempTokens.append(self.Tokens[i+index])
                i+=przesunięcie
            elif token['pattern'] == CharToken.after: i+=1
            else:
                tempTokens.append(token)
                i+=1
        self.Tokens = tempTokens

    def fsmGroup6(self, i, pattern):
        test = False
        y = 0
        def getToken():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'get', i)

            if i+fsm.counter<len(self.Tokens)-1 and self.Tokens[i+fsm.counter]['pattern'] in pattern: return Event.ACCEPT
            return Event.REJECT
        
        def checkEND():
            if test: print(fsm.state, self.Tokens[i+fsm.counter], fsm.counter, 'check', i)

            if i+fsm.counter<len(self.Tokens)-3 and self.Tokens[i+fsm.counter+3]['pattern']==CharToken.after and self.Tokens[i+fsm.counter+1]['pattern'] in CharToken.before:
                return Event.DEK
            elif i+fsm.counter<len(self.Tokens)-2 and self.Tokens[i+fsm.counter+2]['pattern'] in CharToken.before:
                return Event.Y
            elif i+fsm.counter<len(self.Tokens)-1 and self.Tokens[i+fsm.counter+1]['pattern']==CharToken.seqOfDigit and \
                self.Tokens[i+fsm.counter]['pattern']==CharToken.seqOfDigit and \
                len(self.Tokens[i+fsm.counter]['char'])>len(self.Tokens[i+fsm.counter+1]['char']):
                return Event.LATA
            elif i+fsm.counter<len(self.Tokens)-1 and self.Tokens[i+fsm.counter+1]['pattern'] in CharToken.before:
                return Event.D
            return Event.REJECT
        
        def endYP():
            nonlocal y; y=2
            num = -int(self.Tokens[i+fsm.counter]['char'])
            self.Tokens[i+fsm.counter]['char'] = num
            self.Tokens[i+fsm.counter+1]['char'] = num
            return Event.END
        
        def endYY():
            nonlocal y; y=2
            self.Tokens[i+fsm.counter+1]['char'] = ''.join([self.Tokens[i+fsm.counter]['char'][:len(self.Tokens[i+fsm.counter]['char'])-len(self.Tokens[i+fsm.counter+1]['char'])], self.Tokens[i+fsm.counter+1]['char']])
            return Event.END
        
        def endYYP():
            nonlocal y; y=2
            self.Tokens[i+fsm.counter-1]['char'] = -int(self.Tokens[i+fsm.counter-1]['char'])
            self.Tokens[i+fsm.counter]['char'] = -int(self.Tokens[i+fsm.counter]['char'])
            return Event.END
        
        def endYPYB():
            nonlocal y; y=4
            self.Tokens[i+fsm.counter]['char'] = -int(self.Tokens[i+fsm.counter]['char'])
            self.Tokens[i+fsm.counter+1]['char'] = int(self.Tokens[i+fsm.counter+2]['char'])
            return Event.END


        # 1901 - 40 ---> 1901 - 1940
        routes = [{'currState':States.S,    'event':Event.D,        'newState': States.ACCEPT,  'action': endYP},
                  {'currState':States.S,    'event':Event.DEK,      'newState': States.ACCEPT,  'action': endYPYB},
                  {'currState':States.S,    'event':Event.LATA,     'newState': States.ACCEPT,  'action': endYY},

                  {'currState':States.S,    'event':Event.Y,        'newState': States.D,       'action': getToken},
                  {'currState':States.D,    'event':Event.ACCEPT,   'newState': States.ACCEPT,  'action': endYYP},

                  {'currState':States.S,    'event':None,           'newState': States.REJECT,  'action': Action.reject},
                  {'currState':States.D,    'event':None,           'newState': States.REJECT,  'action': Action.reject},
                  
                  {'currState':States.ACCEPT,   'event':Event.END,      'newState': States.STOP,    'action': None},
                  {'currState':States.REJECT,   'event':Event.REJECT,   'newState': States.STOP,    'action': None}]

        
        fsm = FSM(routes = routes, action = checkEND, correct=[Event.ACCEPT, Event.END, Event.D, Event.Y, Event.DEK, Event.LATA])
        fsm.run()

        if y:   return 0, fsm.counter+y, 1
        return 0, 1, 0


    def remSeq(self):
        '''Po konwersji usuwa "nieistotne" sekwencje cyfr.'''
        tempTokens = []
        year = 0
        for token in self.Tokens:
            if token['pattern']==CharToken.year: year = 1
        if year:
            for token in self.Tokens:
                if token['pattern'] not in [CharToken.seqOfDigit]: tempTokens.append(token)
        else:
            for token in self.Tokens:
                tempTokens.append(token)
        self.Tokens = tempTokens


    def minMax(self):
        tempTokens = []
        for token in self.Tokens:
            tempTokens.append(int(token['char']))

        mini = min(tempTokens)
        maxi = max(tempTokens)

        self.Tokens = [mini, maxi]