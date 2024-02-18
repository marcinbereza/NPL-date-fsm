# Date Range Extraction with FSM
This project automatically converts a large dataset of varied date expressions including different formats, notes, Roman numerals, and period markers into standardized year ranges using a logical finite state machine.


## What Is a Finite State Machine (FSM)?
A finite state machine (FSM) is a model of computation based on **states** and **transitions** between them triggered by incoming **events** or inputs.

At any given moment, the system is in a specific state and uses the current input to decide which state to move to next and what action to take. This makes it easier to structure pattern recognition and context handling without relying on deeply nested conditional logic.


## ⚙️ Processing Pipeline
The `Tokenizer` class processes a raw date string step by step through a sequence of methods, where most stages rely on dedicated Finite State Machines (FSMs) - seven FSMs in total across the pipeline and rule-based transformations:

1. **`setFormula(date)`**
   Loads the raw input date string into the tokenizer instance.

2. **`getSingleTokens()`**
   Splits the input text into individual character tokens, storing each character's original value, index position, and assigned class/pattern (such as digits, letters, Roman numeral characters, spaces, or separators).

3. **`getMultiTokens()`** *(FSM)*
   Uses an FSM to group consecutive single tokens of matching character classes into multi-character tokens (e.g., sequences of digits, letters, or Roman numerals) and resets/starts a new token group when a different token type appears.

4. **`getReduce()`**
   Uses regular expressions to normalize varied lexical and Polish expressions - including month names, number words, decades, thirds (*tercja*), turn-of-period markers (*przełom*), year expressions, BCE/CE markers (*przed naszą erą* / *naszej ery*), quarters (*ćwiartka*), thousands, and typos/variants—into unified, consistent forms for downstream steps.

5. **`wiek()`** *(FSM)*
   Handles century expressions and multipliers, converting centuries into their corresponding year ranges (for example, *wiek XIX* → `1800–1900`) and applying appropriate scaling/offset logic.

6. **`groupDate()`** *(FSM)*
   Uses an FSM to detect standard date formats (`DD-MM-YYYY`, `YYYY-MM-DD`, `MM-YYYY`) and extract the year components.

7. **`połowa_ćwiartka()`** *(FSM)*
   Uses an FSM (the most extensive state machine in the pipeline) to resolve compound expressions involving halves, quarters, decades, and centuries—such as *"druga dekada XX wieku"* or *"pierwsza połowa lat dwudziestych XX wieku"*—into concrete year ranges.

8. **`roman()`** *(FSM)*
   Converts Roman numerals into Arabic numbers while accounting for era context (BCE vs. CE / *p.n.e.* vs. *n.e.*).

9. **`remZero()`**
   Removes leftover leading/stray zeros that are no longer needed after earlier transformations.

10. **`ok()`** *(FSM)*
    Handles approximate expressions (*"około"*), subtracting 4 years from the lower bound and adding 5 years to the upper bound of the range.

11. **`years()`** *(FSM)*
    Expands abbreviated year ranges into full year values (for example, turning shorthand like `1945–54` into `1945–1954`).

12. **`remSeq()`**
    Removes remaining irrelevant digit sequences that do not represent valid target years.

13. **`minMax()`**
    Extracts the minimum and maximum numeric year values from the resulting tokens to form the final output range.