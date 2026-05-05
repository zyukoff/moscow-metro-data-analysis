# Source notes

Raw station and line data were taken from the open `nalgeon/metro` dataset.

For this project only Moscow records were used. During preprocessing, several rows with obviously corrupted coordinates were removed by bounding-box filtering for the Moscow region.

The project is educational and does not claim to reproduce the official Moscow metro transfer model. Transfer links are approximated by matching equal station names across different lines.
