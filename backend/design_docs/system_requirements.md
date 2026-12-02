# **AI League of Legends Match Outcome Predictor**

# **1\. Introduction**

In League of Legends, a global esports industry worth billions, millions of matches are lost before the characters even step onto the field costing players rankings, time, and immense competitive frustration. The root of the problem lies in the pre-game "Draft Phase," a high-stakes, fast-paced tactical match where teams pick their character lineups; with tens of thousands of potential team compositions, human intuition fails to calculate optimal synergies and counters under strict 30 second decision timers. This creates a massive market demand among competitive gamers, esports casters, and tournament analysts for an intelligent, real-time edge.   
Our solution, the AI League of Legends Match Outcome Predictor, directly solves this problem by deploying a machine learning model that analyzes draft choices in real time, calculating instant win probabilities and delivering actionable tactical recommendations before the game even starts. By transforming complex historical match data into immediate, low-latency visual insights and an interactive draft simulator, our platform empowers players to consistently turn pre-game losses into wins, capturing a deeply engaged target audience of competitive gamers and positioning itself as an indispensable analytics tool across the rapidly growing gaming and esports ecosystem.

# **2\. Glossary**

| Term | Definition | Type |
| :---- | :---- | :---- |
| **Player** | An individual human user participating in a 5v5 match. | Game Domain |
| **Champion** | A unique, controllable game character selected by a player, possessing distinct abilities, roles, and combat strengths. | Game Domain |
| **Runes** | Customizable passive perks selected before a match to enhance a champion’s base statistics (e.g., defense, attack speed, or damage). | Game Domain |
| **Spells** | Tactical active abilities chosen by a player that can be activated during battle (e.g., short-range teleportation or healing). | Game Domain |
| **Draft Phase** | The turn-based pre-match selection process where both teams select their champions, runes, and spells while banning specific champions. | Game Domain |
| **Build** | The combined tactical setup of a champion, including their chosen runes, spells, and equipment for a specific match. | Game Domain |
| **Prediction Model** | A machine learning algorithm trained on historical match data to estimate the probability of a future event, such as a match win or loss. | System / ML |
| **Feature Vector** | A structured list of numerical variables (encoded champions, runes, and player stats) passed into the prediction model for processing. | System / ML |
| **API (Application Programming Interface)** | The communication protocol used by the web application to fetch data from game servers or pass data between frontend and backend. | Software Dev |
| **Inference Latency** | The duration of time between when a user submits a draft update and when the backend prediction model returns an updated win probability. | Software Dev |

# **3\. User Requirements**

## **Functional Requirements**

* **User Requirement 1 (Functional):** The system shall provide an interactive web interface that allows users to manually select champions, runes, and spells for both teams and automatically update predicted match win probabilities as draft selections are modified.   
  * **Rationale:** Players and analysts need a convenient way to evaluate different team compositions and understand how individual selections influence predicted match outcomes   
* **User Requirement 2 (Functional):** The system shall analyze predicted match losses and generate actionable recommendations on how to alter draft choices to turn a predicted Loss into a Win.  
  * **Rationale:** Players want to understand why a specific team setup is predicted to lose and receive concrete suggestions on which character or ability changes would improve their chances.  
* **User Requirement 3 (Functional):** The system shall provide an interactive Draft Practice Mode that enables users to execute a turn-based champion selection phase against an automated AI bot (supporting Random or Optimal AI modes) to practice drafting strategies in real time.  
  * **Rationale:** Competitive players and coaches need an active training environment to practice strategic decision-making, evaluate counter-picks, and test drafting strategies against realistic opponent behavior without committing to a full game match. 

## **Non-Functional Requirements**

* **User Requirement 4 (Non-Functional):** The system shall deliver real-time prediction updates within the strict time limits of the live Draft Phase.  
  * **Rationale:** During live draft phases, players have as little as 30 to 60 seconds to make selections; long processing delays render the tool unusable.  
* **User Requirement 5 (Non-Functional):** The system shall feature an intuitive and smooth user interface (UI) designed for fast-paced decision-making.  
  * **Rationale:** A complex or cluttered UI will hinder users during time-sensitive draft windows.  
* **User Requirement 6 (Non-Functional):** The system shall provide accurate and reliable predictions that reflect actual game outcomes.  
  * **Rationale:** Inaccurate predictions will mislead users and render the predictor useless.

# **4\. System Requirements**

## **Functional System Requirements**

### **System Requirement 1.1: Offline Model Training & Pipeline (User Requirement 1\)**

* **Description:** Ingest historical match datasets, preprocess game parameters, and train the machine learning prediction model offline so it is ready to serve live predictions.   
* **Inputs and Source:** Historical match records (including win/loss labels, champion IDs, rune choices, spell choices, and player stats) sourced from Riot Games API / dataset files.  
* **Outputs:** A fully trained, serialized prediction model file ready for deployment.   
* **Precondition:** Raw historical match dataset is validated and stored on the backend server.   
* **Algorithm/Action:**  
1. Load and clean raw historical match data.  
2. Perform feature encoding on categorical variables (e.g., mapping Champion IDs and Runes to numerical feature vectors).  
3. Split data into training and validation sets.  
4. Train the prediction model using historical features against true match outcomes (Win/Loss).  
5. Evaluate model performance using $K$\-Fold Cross-Validation and save the trained model artifact to the server.  
* **Postcondition:** The trained prediction model is serialized and available for the backend prediction API to load. 

### **System Requirement 1.2: Real-Time Live Draft Prediction (User Requirement 1\)**

* **Description:** Receive user-submitted draft selections through the web application, process the selected champion, rune, and spell configurations, and generate updated match win probabilities using the trained prediction model.   
* **Inputs and Source:** Draft selection events (current champion, rune, and spell picks for all 10 players) submitted via the user interface, previously trained prediction model.   
* **Outputs:** Updated win/loss probability percentage and match prediction state displayed on the UI overlay.   
* **Precondition:** The trained prediction model artifact (from System Requirement 1\) is loaded and running on the backend server.   
* **Algorithm/Action:**  
1. The user selects or modifies a champion, rune, or spell through the web interface.  
2. The application updates the current draft state.  
3. FeatureEncoder converts the updated draft into a feature vector.  
4. PredictionEngine processes the feature vector.  
5. PredictionResult stores the calculated probabilities.  
6. The web application displays the updated prediction.  
* **Postcondition:** The user interface reflects the updated win probability score based on the latest draft pick. 

### **System Requirement 2 (Mapped to User Requirement 2\)**

* **Description:** Generate and recommend the minimum possible change(s) necessary to convert a predicted Loss into a Win.  
* **Inputs and Source:** Current draft feature vector and predicted Loss outcome from the prediction model.  
* **Outputs:** Ranked list of recommended character, rune, or spell modifications with updated win probabilities.  
* **Precondition:** A match outcome prediction has been calculated as a Loss.  
* **Algorithm/Action:**  
1. Swap variables (Spells, Runes, Champions) with alternate high-win-rate options.  
2. Re-evaluate each candidate setup through the prediction model.  
3. Identify the smallest number of variable modifications required to shift the prediction from Loss to Win.  
4. Order recommendations by ease of substitution (e.g., suggesting a Rune change before suggesting a full Champion swap).  
* **Postcondition:** Recommended draft adjustments are rendered on screen for user review.

**System Requirement 3 (Mapped to User Requirement 3\)**

* **Description:** Execute a turn-based, interactive drafting loop between the user and an AI bot opponent, updating win probabilities and executing automated bot selections until both 5-player team compositions are complete.  
* **Inputs and Source:** User pick/ban selections submitted via the interactive UI, selected AI bot difficulty mode (Random or Optimal AI), and the loaded ML prediction model.  
* **Outputs:** Turn-by-turn draft state updates, automated bot pick/ban selections, and real-time updated match win probabilities after every selection turn.  
* **Precondition:** The user has initiated a new Draft Practice session and selected an AI bot difficulty setting.  
* **Algorithm/Action:**  
  1. Initialize a blank 10-player draft state following standard League of Legends pick/ban sequence rules.  
  2. Await user input when the turn indicator marks a user pick or ban phase.  
  3. Evaluate state when the turn indicator advances to the AI bot:  
     * **Random AI Mode:** Randomly select an unbanned, unpicked champion from the available champion pool.  
     * **Optimal AI Mode:** Iterate through all valid available champions in the candidate pool, pass each hypothetical draft vector through the loaded ML prediction model, and select the champion that maximizes the bot team's predicted win probability.  
  4. Lock in the selected champion for the active slot, advance the turn counter, and pass the new 10-player draft state vector into the prediction model pipeline to recalculate match win probabilities.  
  5. Render the updated draft grid and current win probability on the interface overlay within 2 seconds of each action.  
* **Postcondition:** The completed 10-player draft composition and final predicted match outcome are rendered on screen, enabling the user to reset or review the practice session.

## **Non-Functional System Requirements**

### **System Requirement 4 (Mapped to User Requirement 4\)**

* **Requirement:** The prediction processing delay must not interfere with live drafting.  
* **Method of Verification:** Automated performance test scripts will measure backend API response times under simulated load. Verification is achieved if response time stays under 2.0 seconds for 95% of API requests.

### **System Requirement 5 (Mapped to User Requirement 5\)**

* **Requirement:** The user interface layout must present complex prediction data and draft options clearly, enabling low-friction navigation without confusing the user.   
* **Method of Verification:** User Acceptance Testing (UAT) and usability evaluations with a sample group of test users. Verification is achieved if 90% of test participants complete a draft setup without asking for assistance or encountering navigation errors, and rate the interface usability as "Satisfactory" or higher. 

### **System Requirement 6 (Mapped to User Requirement 6\)**

* **Requirement:** The machine learning model must demonstrate high predictive accuracy.  
* **Method of Verification:** K-Fold cross-validation performed on a held-out evaluation dataset of historical matches. Verification is achieved if the model demonstrates \>= 70% predictive accuracy across all test runs.  
  