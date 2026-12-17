# Terms used in architecture design

These words are used throughout this document only with the meanings given here.

These words are used throughout this document only with the meanings given here.

- **problem statement**: a sentence stating "what this software must make hold", which must be observable and judgeable as true or false. It is given by the person who defines the requirement; whoever writes the code must not write it in on their behalf.
- **state machine**: a finite table holding a set of states and a set of events, where an event takes the system from one state to another.
- **state**: the condition the system is in right now. **event**: a fact that has happened and that the system must respond to.
- **declaration**: the form a layer presents to the outside, stating what the layer provides and requires, e.g. a type, an interface, or the definition of a state machine; a declaration is not an implementation.
- **answer**: what a layer hands to the layer above. Intermediate data that the layer above cannot read and only this layer knows is called **internal**.
- **essential and accidental**: these two words have meaning only relative to the problem statement. Logic that still holds after the implementation is replaced is essential; details that exist only because of one implementation choice are accidental.
- **oracle**: the basis for judging whether one execution is right or wrong, i.e. the thing used to answer "where does the expected value come from".
- **invariant**: a sentence that must hold at every moment; it is not used to predict output, only to rule out a whole class of errors.

