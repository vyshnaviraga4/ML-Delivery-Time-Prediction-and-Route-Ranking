\# API Integration Module



\## Overview

This module integrates external APIs for the ML-Based Delivery Time Prediction and Route Ranking project.



\## Technologies Used

\- Python

\- Requests

\- Python-dotenv

\- TomTom Routing API

\- TomTom Traffic Flow API

\- Open-Meteo Weather API



\## Module Features



\### 1. TomTom Routing API

\- Retrieves route information.

\- Calculates route distance.

\- Estimates travel time.

\- Retrieves traffic delay information.



\### 2. Traffic API

\- Retrieves current vehicle speed.

\- Retrieves free-flow speed.

\- Provides current travel time.

\- Helps identify traffic conditions.



\### 3. Weather API

\- Retrieves current temperature.

\- Retrieves humidity.

\- Retrieves precipitation.

\- Retrieves weather conditions.

\- Retrieves wind speed.



\### 4. Distance Calculator

\- Calculates delivery distance using TomTom route information.



\### 5. Route Comparison and Ranking

\- Compares available routes.

\- Ranks routes based on travel time, traffic delay and distance.

\- Recommends the fastest route among the available candidates.



\## Project Folder Structure



api\_integration/

\- tomtom\_api.py

\- traffic\_api.py

\- weather\_api.py

\- distance\_calculator.py

\- route\_comparison.py

\- README.md



\## API Key Configuration



Store the TomTom API key in the project root `.env` file:



TOMTOM\_API\_KEY=your\_api\_key



Never upload the `.env` file to GitHub.



\## Testing



Run the following commands from the project root:



py test\_tomtom.py

py test\_traffic.py

py test\_weather.py

py test\_distance.py

py test\_route\_comparison.py

py test\_api\_integration.py

