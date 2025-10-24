# opentrons_api
`opentrons_api` is a python package to interact with Opentrons robots in a more modular way. This API is able to 1) send atomic HTTP commands to your Opentrons platform, 2) have higher abstraction object such as pipettes or containers to easily interface with 3) is able to track content in containers, including compounds and corresponding concentrations.
## Motivation
Why not use opentrons own API? The reason why I build this is to have a more modular way to use the opentrons. For example, using this API, one might easily implement:
- camera
- sensor
- robotarm
- notification system

Furthermore, you have more freedom in the API itself. You can create more complex commands, exemplified in [formulater.py](src/opentrons_api/formulater.py), in which:
- a transfer command which can take higher volumes than the maximum volumes of the pipettes
- serial dilution
- formulate from csv file

## Installation

## Usages

## TODO
- Empty / partially filled plate -> added all empty wells as containers automatically
- Installable packages
- Water is implicit solvent