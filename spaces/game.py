# -*- coding: utf-8 -*-
""" El Farol Bar space implementation """

from EcoSimpy import Space
import random


class EFBGame(Space):
    """ Abstract Market """

    STRATEGY = ['GOING', 'NOT GOING']

    def __init__(self, simulation, name):
        """ Intialize The el Farol Game

        The space variables (payoffs, comfort_limit, bar_capacity)
        are created from spaces_init in scenarios.json.
        """
        super().__init__(simulation, name)

        self.number_of_agents = 0
        self.frequency = [random.randint(0, 100)]

    def reset_state(self):
        """ Histórico de frequências volta ao inicial (início de um run) """
        self.frequency = [random.randint(0, self.bar_capacity)]

    def update(self):
        """ Implemented by subclass - Testing update """
        if self.my_step == 0:
            self.reset_state()
        self.play()

    def play(self):
        """ here the players play the game """
        self.collect_strategies()
        self.calculate_bar_occupancy()
        self.calculate_bar_utilization()
        self.notify_frequency()
        # self.show_frequency()

    def collect_strategies(self):
        """ The Space Get the agents decisions """
        frequency = 0
        not_going = 0
        for agent in self.model.mixed_agents():
            agent_strategy = agent.play()
            if agent_strategy == self.STRATEGY[0]:
                frequency += 1
            elif agent_strategy == self.STRATEGY[1]:
                not_going += 1
            else:
                print("Wrong Strategy. Agent: ", agent.name, " Strategy: ", agent_strategy)
        self.frequency.append(frequency)

    def calculate_perc_frequency(self):
        """ Space calculates the frequency of the agents """
        self.number_of_agents = self.model.agents_number()
        self.perc_frequency.append(self.frequency[self.step] / self.number_of_agents)

    def notify_frequency(self):
        """ The space notify the agents about the frequency """
        for agent in self.model.agents.values():
            agent.get_frequency(self.frequency[-1])  # frequência do step atual

    def show_frequency(self):
        """Show the frequency in the el farol bar"""
        print('This thursday', self.frequency[self.step()],
              ' people are going to the Bar. This represents ',
              self.perc_frequency[self.step()] * 100,
              ' percent of the population'
              )

    def calculate_bar_occupancy(self):
        """ Space calculates the current bar occupancy """
        self.bar_occupancy = self.frequency[-1]  # frequência do step atual

    def calculate_bar_utilization(self):
        """ Space calculates the current bar utilization """
        self.bar_utilization = self.bar_occupancy / self.bar_capacity if self.bar_capacity > 0 else 0   
