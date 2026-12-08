# -*- coding: utf-8 -*-
""" Basic Strategy Class implementation """

import random
import numpy as np
from .el_farol_bar_prediction_model import PredictionModel, Predictor


class Strategy:
    """ Implementation of the strategy class """

    STRATEGY = ['GOING', 'NOT GOING']

    def __init__(self, agent, recall):
        """ Init the strategy of the agent """
        self.agent = agent
        self.recall = recall
        self.strategy_name = "classical"
        self.strategy = self.STRATEGY[0]
        self.target = 0.6
        self.no_of_agents = self.agent.simulation.no_of_agents()
        self.target_no = round(self.agent.space.bar_capacity * self.target)
        self.frequency = list(agent.memory)
        self.prediction_model = PredictionModel(agent, recall)
        # self.set_predictors()
        self.set_all_predictors()

    def set_all_predictors(self):
        """ set all predictors in the model """
        self.predictors = list(self.prediction_model.predictors.keys())

    def set_predictors(self):
        """ Set the predictors for this strategy """
        no_of_predictors = len(self.prediction_model.predictors)
        half_of_predictors = np.int(round(no_of_predictors / 2))
        predictors_to_select = random.sample(range(0, no_of_predictors), half_of_predictors)
        predictors_names = list(self.prediction_model.predictors.keys())
        self.predictors = []
        for predictor_number in predictors_to_select:
            self.predictors.append(predictors_names[predictor_number])

    def select_game(self):
        return self.select_strategy()

    def select_strategy(self):
        self.prediction_model.make_prediction(self.predictors)
        prediction = self.prediction_model.get_best_prediction(self.predictors)

        if prediction > self.target_no:
            self.strategy = self.STRATEGY[1]
        else:
            self.strategy = self.STRATEGY[0]

        return self.strategy

    def get_frequency(self, frequency):
        """ The strategy gets the current frequency in the bar """
        self.frequency.append(frequency)

    def payoff(self, agent_play):
        """ Specialized by subclass """
        self.update_fitness()
        if agent_play == 'GOING':
            if self.frequency[-1] >= self.target_no:
                return -1
            else:
                return 1
        else:
            if self.frequency[-1] >= self.target_no:
                return 1
            else:
                return -1

    def update_fitness(self):
        """ Updates the payoffs of the strategies """
        self.prediction_model.update_fitness(
            self.predictors,
            self.frequency,
            self.target_no
        )

    def selected_predictor(self):
        """Returns the selected predictor and its fitness """
        return self.prediction_model.get_best_predictor(self.predictors)


class LikeCrowded(Strategy):
    """  Strategy Like Crownded """
    def __init__(self, agent, recall):
        super().__init__(agent, recall)
        self.strategy_name = "likeCrowded"
        self.strategy = self.STRATEGY[0]
        # gosta do bar cheio: a partir de 60% da capacidade
        self.target_no = self.agent.space.bar_capacity * 0.6

    def select_strategy(self):
        """ Like Crownded Strategy """
        self.prediction_model.make_prediction(self.predictors)
        prediction = self.prediction_model.get_best_prediction(self.predictors)

        if prediction >= self.target_no:
            self.strategy = self.STRATEGY[0]
        else:
            self.strategy = self.STRATEGY[1]

        return self.strategy

    def payoff(self, agent_play):
        """ Payoff: gosta de ir quando o bar está cheio """
        self.update_fitness()
        crowded = self.frequency[-1] >= self.target_no
        if agent_play == 'GOING':
            return 1 if crowded else -1
        return -1 if crowded else 1


class LikeSixtyPercent(Strategy):
    """ Strategy under sixty percent """
    def __init__(self, agent, recall):
        super().__init__(agent, recall)
        self.strategy_name = "likeSixtyPercent"
        self.strategy = self.STRATEGY[0]
        self.target_no = self.agent.space.bar_capacity*0.6

    def select_strategy(self):
        """ Like Sixty Percent Strategy """
        self.prediction_model.make_prediction(self.predictors)
        prediction = self.prediction_model.get_best_prediction(self.predictors)

        if prediction <= self.target_no:
            self.strategy = self.STRATEGY[0]
        else:
            self.strategy = self.STRATEGY[1]

        return self.strategy

    def payoff(self, agent_play):
        """ Payoff: gosta de ir quando o bar está até 60% da capacidade """
        self.update_fitness()
        comfortable = self.frequency[-1] <= self.target_no
        if agent_play == 'GOING':
            return 1 if comfortable else -1
        return -1 if comfortable else 1


class MeanStrategy(Strategy):
    """ Strategy based on the mean of the attendance history

        O agente usa um único preditor: a média de todas as frequências
        que ele guarda na memória. Vai ao bar se a média prevista não
        ultrapassa o limite de conforto (comfort_limit) do cenário.
    """
    PREDICTOR_NAME = "st_mean_memory"

    def __init__(self, agent, recall):
        super().__init__(agent, recall)
        self.strategy_name = "mean"
        self.strategy = self.STRATEGY[0]
        self.target_no = self.agent.space.comfort_limit
        self.memory = [random.randint(0, self.agent.space.bar_capacity)]


    def set_all_predictors(self):
        """ Usa apenas o preditor de média da memória """
        self.prediction_model.predictors[self.PREDICTOR_NAME] = Predictor(
            name=self.PREDICTOR_NAME,
            function=self.mean_of_memory,
            fitness=[random.random()],
            prediction=[random.randint(0, self.agent.space.bar_capacity)]
        )
        self.predictors = [self.PREDICTOR_NAME]

    def mean_of_memory(self):
        """ Previsão: média de todas as frequências na memória do agente """
        return sum(self.agent.memory) / len(self.agent.memory)

    def select_strategy(self):
        """ Mean Strategy: vai se a média prevista <= limite de conforto """
        self.prediction_model.make_prediction(self.predictors)
        prediction = self.prediction_model.get_best_prediction(self.predictors)

        if prediction <= self.target_no:
            self.strategy = self.STRATEGY[0]
        else:
            self.strategy = self.STRATEGY[1]

        return self.strategy

    def payoff(self, agent_play):
        """ Payoff: ganha se foi e o bar estava confortável, ou se não foi e estava lotado """
        self.update_fitness()
        comfortable = self.frequency[-1] <= self.target_no
        if agent_play == 'GOING':
            return 1 if comfortable else -1
        return -1 if comfortable else 1


class RandomPlay(Strategy):
    """ Strategy under random """
    def __init__(self, agent, recall):
        super().__init__(agent, recall)
        self.strategy_name = "random"

    def select_strategy(self):
        """ Random Strategy """
        return random.choice(self.STRATEGY)
