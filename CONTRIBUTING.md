# Building these templates together

These templates come from machines we run. That is their strength and their limit: we can only
measure what stands on our bench. If you work with PLCs, sensors or brokers every day, you have
hardware, firmware and failure cases we have never seen. This page says how to add what you know.

Nobody is asked for free work here. A contribution can be five minutes: one fact from your bench.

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

A contribution that is measured is named in the template: the device you ran it on goes into its
list of proven hardware with your GitHub name, unless you ask us not to.

## Where to talk

- An issue in [this repository](https://github.com/zboardio/coreflux) for anything that should be kept.
- The Coreflux community Discord for a first conversation or a quick question:
  https://discord.com/invite/A3pPrptNMm

Working with an AI assistant on a template? [`AGENTS.md`](AGENTS.md) holds the rules for that.
