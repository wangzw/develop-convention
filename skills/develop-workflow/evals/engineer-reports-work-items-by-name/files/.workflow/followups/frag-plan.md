# #85 fragment the reply packets

Issue: #85. Dispatcher: architect-main.

## P1 does fragmenting at the sender lose packets under the VM network?

Probe only: answer the question, change nothing.

## W1 fragment rule

Split replies larger than the path MTU at the sender.

## W2 re-ensure after a network change

Run Ensure again when the interface set changes.

## W3 VM fragmentation test

An end-to-end test in the VM. Starts after #63 lands.

## W4 spec documents

Document the fragment rule in the protocol spec.
