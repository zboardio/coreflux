# An open call: build this knowledge with us

These templates come from machines we run. That is their strength and their limit: we can only
measure what stands on our bench. If you work with PLCs, sensors or brokers every day, you have
hardware, firmware and failure cases we have never seen.

So this is an open call to OT and automation engineers: join, take part, and help improve and
extend what is written down here. The aim is shared knowledge that the next engineer can rely on,
whichever vendor's controller is in the cabinet. Taking part can be five minutes: one fact from
your bench.

## Small ways in

- **Tell us what your device reports.** Run a template against a CPU, a firmware or a module we
  have not had and open an issue with what you saw: the model, the firmware, the engineering tool's
  version, the broker version, and what came out. "It works on a CPU 1513 with V2.9" is useful.
  So is "it does not, and here is the error".
- **Correct us.** A wrong meaning of a vendor's code, a wrong name, a step in a guide that no
  longer matches the tool: an issue with the source you read is enough.
- **Fill a gap we name.** Each template's `README.md` lists what was not yet exercised on real
  hardware, and has a "Help wanted" list where there is one. Pick an item, measure it, report it.
- **Improve what people see.** A clearer dashboard, a better alert rule, a shorter guide.
- **Bring another family or another vendor.** Open an issue first, so the design can be agreed
  before you spend the time.

## How to report a measurement

Say what was measured, on what, and how:

1. The device: vendor, model, order number, firmware.
2. The tools: engineering tool and its version, the broker version.
3. What you did, and what the template published or stored. Paste the topic and the payload.
4. What you expected instead, if it differs.

**Share no plant data.** Remove serial numbers, station names, location designations, IP
addresses and people's names from every export, payload and screenshot before you post it.

## Pull requests

- Change the notebook source in `src/<notebook>.lotnb.md`; the maintainers render the `.lotnb`
  and regenerate `VERIFICATION.md` on a fresh broker.
- Keep the template's `README.md` and its notebooks saying the same thing.
- State the broker version you tested on, and for a PLC change the CPU, firmware and tool version.
- Use the example names of the template (`acme/site01/…`, `192.168.1.x`), never your own estate's.
- A template may add rules of its own in its `README.md` (the PLC kits do: a byte of a data block
  never moves). They apply on top of this page.

## Credit

What you measure stays yours in the record. The device you ran a template on goes into that
template's list of proven hardware together with your GitHub user name (the account that opened
the issue or the pull request), so readers see who proved what. Tell us if you prefer not to be
named.

## Where to talk

- An issue in [this repository](https://github.com/zboardio/coreflux) for anything that should be kept.
- The Coreflux community Discord for a first conversation or a quick question:
  https://discord.com/invite/A3pPrptNMm

Working with an AI assistant on a template? [`AGENTS.md`](AGENTS.md) holds the rules for that.
