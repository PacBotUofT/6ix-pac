# Pathfinding Algorithm Testing

## Files and Descriptions

- **`algo_testing.py`**: This script generates 1000 random test cases and writes the results into `path_comparison.csv`. Only cases where the paths or path lengths are not the same will be recorded.

- **`path_comparison.csv`**: The output CSV file containing the test cases and results from `algo_testing.py`. The CSV file will have the following columns:
  - `Start_X`, `Start_Y`, `Goal_X`, `Goal_Y`
  - `A*_Path_Length`, `Bidirectional_A*_Path_Length`
  - `Paths_Same`, `Path_Lengths_Same`
  - `Time_A*_ns`, `Time_Bidirectional_A*_ns`
  
- **`analyze.py`**: This script analyzes the results from `path_comparison.csv` and generates an analysis report into `path_length_analysis.py`. 

- **`visualize_algo.py`**: This script visualizes how both algorithms expand during their search. It first displays the A* algorithm expansion followed by the Bidirectional A* expansion. Note that this script is independent of `algo_testing.py`, so any changes made to the algorithms should be manually applied here.

## Current Findings
- Using Euclidean distance as the heuristic (an underestimate of the cost), the A* algorithm is capable of finding the optimal route.
- The Bidirectional A* algorithm is not guaranteed to find the optimal route.
- Bidirectional Dijkstra's algorithm, however, is guaranteed to find the optimal route.
