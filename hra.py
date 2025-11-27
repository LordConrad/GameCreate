import LittleGameCreator as maker

screen = maker.window(maximize=True)

maker.background("textures/ground.png")

p = maker.player(x=800, y=400, texture='textures/player.png', width=100, height=100, movement="wsad", speed=500,camera="follow")

maker.object(x=600, y=300, width=200, height=200, texture='textures/test_object.png', solid=False)

maker.wait_loop()
