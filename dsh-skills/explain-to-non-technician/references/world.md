# Building the world: four slots, three rules, five tests

The minimal description of a design is four things; fill the metaphor into these four slots; only when all four are filled does the world stand.

| Answer in order | What to find in the world | What it corresponds to in the design |
| --- | --- | --- |
| Who is the object | the thing they handle every day: a ledger, a slip, a box of goods, a folder | object |
| What operation is done | the action done to that thing: stamp, copy a line, weigh once, take one item | operation |
| What situations can arise from this operation | the several cases after doing it: complete, missing item, duplicate submission, full capacity, returned | task states and events |
| Who performs the operation | the person doing it, and the person above them | actor |

Three rules:

- **All four slots need a concrete counterpart they recognise.** If one slot cannot be filled, that world cannot support that part; explain that part in plain language instead of forcing a non-existent role.
- **You choose the world, but from their words.** If they say "reconciliation", use a bookkeeper's office; "shipping", a warehouse; "scheduling", a duty roster. A world unrelated to their work makes them learn two things at once.
- **Only one world.** Changing worlds means relearning every time the setting changes.

**Write the boundary first**: after the first metaphor, immediately write "this metaphor stops being accurate here; from now on I use plain language". Written first it is honest; written last it reads like a retraction.

## Five questions the metaphor must survive

Once the four slots are filled, test it with these five questions; the point where it fails is the boundary, beyond which use plain language.

- **Do it twice**: does doing the same operation twice give the same result as doing it once?
- **Empty and full**: what does the world look like with nothing in it? What happens when it overflows?
- **Stop midway**: if stopped halfway, what is left on the desk and in the cupboard?
- **The reverse**: does this world allow what the design forbids?
- **Cost**: who pays what extra for this choice—another pair of hands, half a day, one more copy?
