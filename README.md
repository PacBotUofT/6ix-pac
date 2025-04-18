# 6ix-Pac

This repository contains code for the Pacbot competition.

There are three main parts, one for each part of the competition's infrastructure:

- A **Go**-based server and game engine
- A **Node.js and Svelte-based** web client serves as a visualizer and game console
- A **Python** bot client for game AI and algorithm

## Table of Contents

1. [Overview](#overview)  
2. [Prerequisites](#prerequisites)  
3. [Installation](#installation)  
4. [Build Instructions](#build-instructions)  
5. [Running the Game](#running-the-game)  
6. [Syncing Future Updates from the Competition Repository](##syncing-future-updates-from-the-competition-repository)
7. [Otheres](#others)

---

## Overview  
The system consists of three main components:  

1. **Game Server** (implemented in Go)  
   - Runs the game logic and maintains the game state.  
   - Sends the serialized game state at **24 FPS**.  
   - Communicates with both the **bot client** and **web client** via WebSockets.  

2. **Bot Client** (implemented in Python)  
   - Runs two **asyncio loops**:  
     - **Loop 1:** Receives messages from the game server, deserializes them, and updates the local game state.  
     - **Loop 2:** Decides the next action based on the current local game state and sends it back to **Loop 1**, which then forwards the action to the game server.  
   - These loops switch execution but are **not truly parallel**.  

3. **Web Client**  
   - Displays the **current game state** in a browser UI.  
   - Able to read **keyboard inputs** to control the game.  

4. **cv_client**
   - sample Python code for creating a Pacbot CV client, with a tutorial notebook explaining how it works

### **Running the System**  
To run the system, you need **three terminal windows**—one for each component:  
- `bot_client`  
- `server`  
- `web_client`  

Additionally, the game can be viewed in a **web browser** via the UI.  

---

## Prerequisites

Ensure you have the following installed:

1. **Git**  
   - To clone the repository.  
   - Check with: `git --version`


2. **Golang**  
    - Follow the official [Go Installation Guide](https://go.dev/doc/install) to download and install Golang.   
    - The initial code was built with [Go v1.21.2](https://go.dev/dl/), but newer versions should work fine due to backward compatibility.   
    - close and reopen terminal and confirm install:  `go version`

3. **Node.js**  
   - [Download](https://nodejs.org/en/download) and install v18.18.0 
   - Confirm install: `node -v`
   - optional: `nodenv` can be used to manage different versions of Node.js


4. **Python 3.9+**  
   - Confirm install: `python3 --version`  
   - Recommended to use latest version for best compatibility.


---

## Installation

1. **Clone the Repository**

   ```bash
   git clone https://github.com/PacBotUofT/6ix-pac.git
   cd 6ix-pac
   ```
   - optional: [generate](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent#adding-your-ssh-key-to-the-ssh-agent) and [add](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/adding-a-new-ssh-key-to-your-github-account) SSH Key so that you don't have to type a passphrase everytime.

2. **Install Web Client Dependencies**  
   (if you plan on running the front-end)

   ```bash
   cd web_client
   npm install
   ```

3. **Install Bot Client Dependencies**  
   - (Optional) Create a virtual environment:
     
     ```bash
     cd ../bot_client
     python3 -m venv venv
     source venv/bin/activate
     ```
     
   - Install required Python packages:
     
     ```bash
     pip3 install websockets
     ```

   (If you skip the virtual environment, just run `pip3 install websockets` in your global environment.)

---

## Build Instructions

1. **Build the Go Server**  
   - From the repository root (`6ix-pac` directory):
     
     ```bash
     cd server
     go build
     ```
     
   - This generates the `pacbot_server` (executable) in the `server` directory.

2. **No Build Required for the Bot Client**  
   - Just ensure Python is installed and dependencies are installed (`websockets`).

3. **No Additional Build Steps for the Web Client**  
   - After installing via `npm install`, you just run it (see [Running the Game](#running-the-game)).

---

## Running the Game

To play or develop locally, start each component in a separate terminal window, **in this order**:

0. **Open three terminal**
    Each in the repository root (`6ix-pac` directory)

1. **Run the Server**
   ```bash
   cd server
   ./pacbot_server
   ```
   
   (On Windows, it might be `pacbot_server.exe`.)

2. **Run the Bot Client**  

   ```bash
   cd bot_client
   python3 pacbotClient.py
   ```
   
   - If you created a virtual environment, make sure it’s activated first:
     
     ```bash
     source venv/bin/activate
     python3 pacbotClient.py
     ```

    **IMPORTANT**
    Please make sure after runing the bot client, the server terminal (first step) shows `[0 -> 1] trusted client connected` as in the screenshot. If you see `[0 -> 1] client connected` without the `trusted` keyword. Navigate to `6ix-pac/config.json` and add the ip address to the "TrustedClientIPs" field.

    ![truested_lient](images/truested_client.png)

3. **Start the Web Client**  

   ```bash
   cd web_client
   npm run dev
   ```

   - By default, it usually runs on [http://localhost:5173/](http://localhost:5173/). Please refer to the message print on the terminal for actual location. Open a browser to view the game UI.  

   ![web_ip](images/web_ip.png)

4. **Run the game**

   See the picture, click here to start the game:
   ![web](images/web_interface.webp)


> **Steps to compile to a static HTML file for use during the competition:**

1. Install dependencies (only needs to be done once after cloning):
   ```bash
   npm install
   ```
2. Build the project:
   ```bash
   npm run prod
   ```
3. Navigate to `./dist/index.html` and open it in your default browser.

---
## Syncing Future Updates from the Competition Repository
To incorporate future updates from the competition repository ([Pacbot-2 GitHub Repository](https://github.com/Pacbot-Competition/Pacbot-2)
), follow the steps below.

### Setup (One-Time Only)

If not already done, make sure you've added the competition repo as a remote and created a tracking branch:


> `competition-base` tracks the upstream competition code.  
> `mergeBranch` is used to merge updates before integrating them into `master`.

1. Fetch latest changes from the competition repository:

```bash
git fetch competition
```

2. Update your local `competition-base` branch:

```bash
git checkout competition-base
git pull competition main 
```

3. Merge into your working merge branch:

```bash
git checkout mergeBranch
git merge competition-base
```

4. Resolve any conflicts if necessary, then commit:

```bash
git add .
git commit -m "Merged updates from competition"
```

5. Push updates to your remote merge branch:

```bash
git push
```

6. Merge into `master` when ready:

```bash
git checkout master
git merge mergeBranch
git push origin master
```


---
## Others

1. If you are interested in the game logic, look into files in `server/game`, the main loop is in `game_engine.go`
2. The AI algorithm is further explained in `bot_client/README.md`
3. Elec team should develop their code in `bot_client`

---

**Enjoy developing and playing with 6ix-Pac!**
