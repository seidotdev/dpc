----------------------------- MODULE DPC -----------------------------
EXTENDS Naturals, FiniteSets
CONSTANTS Keys, Capacity
VARIABLES epoch, write, lookup, claimed, token, sent, done, up, certified
vars == <<epoch,write,lookup,claimed,token,sent,done,up,certified>>
Init == /\ epoch = 0 /\ write = TRUE /\ lookup = FALSE /\ up = TRUE
        /\ claimed = {} /\ token = {} /\ sent = {} /\ done = {}
        /\ certified = {}
Claim(k,g) ==
  /\ up /\ write /\ g = epoch /\ k \notin claimed
  /\ Cardinality(claimed) < Capacity
  /\ claimed' = claimed \cup {k} /\ token' = token \cup {k}
  /\ certified' = IF write /\ g = epoch THEN certified \cup {k} ELSE certified
  /\ UNCHANGED <<epoch,write,lookup,sent,done,up>>
Emit(k) ==
  /\ up /\ k \in token
  /\ token' = token \ {k} /\ sent' = sent \cup {k}
  /\ UNCHANGED <<epoch,write,lookup,claimed,done,up,certified>>
Evidence(k) ==
  /\ up /\ lookup /\ k \in sent /\ done' = done \cup {k}
  /\ UNCHANGED <<epoch,write,lookup,claimed,token,sent,up,certified>>
Change ==
  /\ up /\ epoch = 0 /\ epoch' = 1 /\ write' = FALSE
  /\ UNCHANGED <<lookup,claimed,token,sent,done,up,certified>>
Policy ==
  /\ up /\ write' \in BOOLEAN /\ lookup' \in BOOLEAN
  /\ UNCHANGED <<epoch,claimed,token,sent,done,up,certified>>
Restart ==
  /\ up' = ~up /\ token' = {}
  /\ UNCHANGED <<epoch,write,lookup,claimed,sent,done,certified>>
Next == Change \/ Policy \/ Restart \/
        \E k \in Keys : Emit(k) \/ Evidence(k) \/ \E g \in 0..1 : Claim(k,g)
Safety == /\ claimed = certified /\ claimed \subseteq Keys
          /\ sent \subseteq claimed /\ token \subseteq claimed
          /\ done \subseteq sent /\ token \cap sent = {}
          /\ Cardinality(claimed) <= Capacity
Monotone == [][claimed \subseteq claimed' /\ done \subseteq done'
             /\ sent \subseteq sent']_vars
Spec == Init /\ [][Next]_vars
======================================================================
