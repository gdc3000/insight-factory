# Ideas

Ideas for later sessions. None is scheduled.

- **Rerun a driver's current design on each new data cut.** In one of run 2's trap repeats, the agent quoted
  run 1's satisfaction → renewal interval (-0.12 to +2.78) from the driver context and left the driver untested.
  It never reran that design on run 2's data, where the same design reads for (+0.22 to +2.51). The driver
  context names the run that wrote each record, but not that its numbers come from that run's cut. One fix
  reruns each current record's analysis on the new cut in code and shows both intervals. Another labels each
  record's numbers with its cut. This was one of three causes behind satisfaction → renewal failing in 4 of 18
  run 2 repeats. The other two were judgment calls that differ from session to session: a same-quarter design,
  when renewal responds to the previous quarter, and an inconclusive interval read as against because its top
  was too small for the target. Any change to what the agent reads needs a full eval rerun (~$9 at API rates).
