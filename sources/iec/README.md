# IEC: local government election results

`scripts/fetch_iec.sh` downloads into `sources/iec/lge/<event>/<PROV>.csv` (~800 MB, git-ignored; re-fetch on a new machine).
Load with `za_data.iec.load_year(2021)`.

- Events: 2011 = 197 (UTF-16 files), 2016 = 402, 2021 = 1091, 2026 = 1887.
- URL: `https://results.elections.org.za/home/LGEPublicReports/<event>/Downloadable%20Party%20Results/<PROV>.csv` (provinces EC FS GP KN MP NC NP NW WP).
- Voting-district level, every ballot (Ward, PR, DC 40%), every party. Columns: Province, Municipality ("NC061 - RICHTERSVELD"), Ward, VotingDistrict, VotingStationName, RegisteredVoters, BallotType, SpoiltVotes, PartyName, TotalValidVotes, DateGenerated.
- 96–99% of registered voters are in voting districts that exist in consecutive elections, which allows boundary-consistent comparisons.
