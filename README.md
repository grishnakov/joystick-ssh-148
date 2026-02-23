# How to use
***This works for WSL, native Windows setup may be different, I recommend googling how to do ___ for each step if necessary***

## Setup (Highly recommended)

### Setting up SSH config

Inside your `~/.ssh/config` file add the following:
```conf
# name it anything you prefer (I recommend something short)
Host your_preferred_name
  Hostname hostname_of_your_car
  User user_which_you_log_in_with
```
An example config would look like:
```conf
Host ros2
  Hostname ucsdrobocar-148-07
  User pi
```

### Adding SSH key to raspberry pi

Check if you have SSH keys already
```bash
ls ~/.ssh
```
Create ssh key **if you don't have one**:
```bash
ssh-keygen
```
Press enter on each question without typing anything in, to set up the default key. **Definitely do not include a passphrase** (I recommend sticking to that, otherwise you will have to configure more SSH settings)

**This below only works if you generated the default SSH key**
```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub ros2 #(ros2 is what comes after Host in your ssh config file)
```
Type in your password.

Now you should be able to do the following, to SSH into your raspberry pi without using a password with this command (will be needed soon):

```bash
ssh ros2
```
Should not require a password anymore.

## Joystick connection:
0. Recommended to have tmux (otherwise you will need too many separate ssh connections). [Simple guide](https://hamvocke.com/blog/a-quick-and-easy-guide-to-tmux/)
1. [Install uv](https://docs.astral.sh/uv/getting-started/installation/) on both your laptop and raspberry pi:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. git clone this repo on both your laptop and raspberry pi:

```bash
git clone https://github.com/grishnakov/joystick-ssh-148.git
```

3. On your raspberry pi, inside the repo you just cloned:

```bash
sudo chmod 777 /dev/uinput #allowing python to modify your input directory
uv run logi710.py #or radiomaster_pocket.py
```

4. On your laptop, you will need two terminal windows (tmux recommended)
Window 1 (creates an ssh tunnel connecting your port 5000 on localhost with the internal port 5000 on your raspberry pi):
```bash
ssh -N -L 5000:127.0.0.1:5000 ros2
```

5. In another window from inside the `joystick-ssh-148` repo:

```bash
uv run main.py 127.0.0.1 -p 5000
```



This results in `/dev/input/js0` existing on your raspberry pi, and will be identical to the actual logitech joystick. The buttons are mapped identically.