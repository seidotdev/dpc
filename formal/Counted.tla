----------------------------- MODULE Counted ------------------------------
EXTENDS Naturals, FiniteSets
CONSTANTS Keys, Capacity
VARIABLES epoch, write, lookup, count, tokens, sends, done, up, bad, ticket
vars == <<epoch,write,lookup,count,tokens,sends,done,up,bad,ticket>>
Init == /\ epoch = 0 /\ write = TRUE /\ lookup = FALSE /\ up = TRUE
        /\ count = [k \in Keys |-> 0] /\ sends = count /\ tokens = {}
        /\ done = {} /\ bad = FALSE /\ ticket = 0
Used == {k \in Keys : count[k] > 0}
Claim(k) ==
  /\ up /\ write /\ ticket = epoch /\ count[k] = 0
  /\ Cardinality(Used) < Capacity
  /\ count' = [count EXCEPT ![k] = @ + 1] /\ tokens' = tokens \cup {k}
  /\ bad' = (bad \/ ~write \/ ticket # epoch)
  /\ UNCHANGED <<epoch,write,lookup,sends,done,up,ticket>>
Emit(k) ==
  /\ up /\ k \in tokens
  /\ tokens' = tokens \ {k} /\ sends' = [sends EXCEPT ![k] = @ + 1]
  /\ UNCHANGED <<epoch,write,lookup,count,done,up,bad,ticket>>
Evidence(k) ==
  /\ up /\ lookup /\ sends[k] > 0 /\ done' = done \cup {k}
  /\ UNCHANGED <<epoch,write,lookup,count,tokens,sends,up,bad,ticket>>
Change ==
  /\ up /\ epoch = 0 /\ epoch' = 1 /\ write' = FALSE
  /\ UNCHANGED <<lookup,count,tokens,sends,done,up,bad,ticket>>
Refresh ==
  /\ up /\ ticket' = epoch
  /\ UNCHANGED <<epoch,write,lookup,count,tokens,sends,done,up,bad>>
Policy ==
  /\ up /\ write' \in BOOLEAN /\ lookup' \in BOOLEAN
  /\ UNCHANGED <<epoch,count,tokens,sends,done,up,bad,ticket>>
Restart ==
  /\ up' = ~up /\ tokens' = {}
  /\ UNCHANGED <<epoch,write,lookup,count,sends,done,bad,ticket>>
Discard(k) ==
  /\ up /\ k \in tokens /\ tokens' = tokens \ {k}
  /\ UNCHANGED <<epoch,write,lookup,count,sends,done,up,bad,ticket>>
Next == Change \/ Policy \/ Restart \/ Refresh \/
        \E k \in Keys : Emit(k) \/ Evidence(k) \/ Claim(k) \/ Discard(k)
Safety == /\ ~bad /\ Cardinality(Used) <= Capacity
          /\ \A k \in Keys : /\ count[k] <= 1
                             /\ sends[k] + (IF k \in tokens THEN 1 ELSE 0) <= count[k]
                             /\ k \in done => sends[k] > 0
Monotone == [][done \subseteq done' /\ \A k \in Keys :
                    count[k] <= count'[k] /\ sends[k] <= sends'[k]]_vars
Spec == Init /\ [][Next]_vars
============================================================================
