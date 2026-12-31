# Contributing to FireTower

Thanks for wanting to help. You do not need to be an expert, and small fixes count.

## Found a bug or have an idea?

Open an issue and tell us what you saw or what you would like to see. For a bug, include the steps that caused it.

## Want to change something?

1. Fork this repo. That gives you your own copy.
2. Make a new branch with a short name, such as `fix-readme-typo`.
3. Make your change. Keep each pull request to one thing.
4. Test it. Say in the pull request what you ran and what happened.
5. Open a pull request.

Every change is reviewed before it goes in. For anything big, open an issue first so we can talk it over before you put the time in.

## Good places to start

- Help improve the smoke model in `ml/`. Catching smoke sooner is the biggest need.
- Write one of the missing service nodes listed in [`docs/running_ros2.md`](docs/running_ros2.md)
- Load the network settings from the files in `scenarios/`, since the network emulator does not read them yet
- Update `vision/firetower_vision.py` to work with the newest MediaPipe
- Make the setup steps clearer

## Please do not

- Add passwords, keys or anyone's personal information
- Add photos or data you do not have the right to share
- Upload large datasets. Link to them instead.

## Who owns what you send in

By sending in a change, you confirm that it is your own work, or that you have permission to share it. You keep the credit for it, and you allow Joshua Ellenbrook to use, change and share it as part of FireTower.

Please do not add code that comes with a license, such as GPL or AGPL, without opening an issue first.

Please follow the [code of conduct](CODE_OF_CONDUCT.md).
