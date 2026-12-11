# -*- coding: utf-8 -*-
""" Prediction Model for the El Farol Problem """

import random
from dataclasses import dataclass, field
from typing import Callable

import numpy as np


@dataclass
class Predictor:
    """Predictor structure used by the prediction model."""
    name: str
    function: Callable[[], int]
    fitness: list[float] = field(default_factory=list)
    prediction: list[int] = field(default_factory=list)


class PredictionModel:
    """ The prediction model that the agent uses to choose the strategy
        Arthur's paper (1994) strategies
        1. the same as last week's
        2. a mirror image around 50 of last week's
        3. a (rounded) average of the last four weeks
        4. the trend in last 8 weeks, bounded by [0,100]
        5. the same as 2 weeks ago (2-period cycle detector)
        6. the same as 5 weeks ago (5-period cycle detector)
    """

    def __init__(self, agent, recall):
        """ Init the strategy of the agent """
        self.model_name = "no_prediction"
        self.agent = agent
        self.recall = recall
        self.no_of_agents = self.agent.simulation.no_of_agents()

        predictor_functions = {
            'st_same_lw': self.st_same_lw,
            # 'st_mirror_50_lw': self.st_mirror_50_lw,
            'st_round_avg_4w': self.st_round_avg_4w,
            'st_trend_8w': self.st_trend_8w,
            'st_same_2w': self.st_same_2w,
            'st_same_5w': self.st_same_5w
        }
        self.predictors = {
            name: Predictor(
                name=name,
                function=function,
                fitness=[self.agent.random.random()],
                prediction=[self.agent.random.randint(0, self.agent.space.bar_capacity)]
            )
            for name, function in predictor_functions.items()
        }
        self.fitness_function = FitnessFunction(self)

    @property
    def predictors_fitness(self):
        """Compatibility view of predictors fitness per predictor name."""
        return {name: predictor.fitness for name, predictor in self.predictors.items()}

    @property
    def predictions(self):
        """Compatibility view of predictions per predictor name."""
        return {name: predictor.prediction for name, predictor in self.predictors.items()}

    def step(self):
        """ get agent step """
        return self.agent.my_step

    def no_of_agents(self):
        """ Returns the number of agents """
        self.no_of_agents = self.agent.simulation.no_of_agents()
        return self.no_of_agents

    def agent_memory(self):
        """ Returns the agent memory """
        return self.agent.memory

    def make_prediction(self, selected_predictors):
        """ The prediction based on the model """
        for name in selected_predictors:
            predictor = self.predictors[name]
            prediction = predictor.function()
            predictor.prediction.append(prediction)

    def update_fitness(self, predictors, going, target_no):
        """ Updates the fitness of the predictors """
        for name in predictors:
            fitness = self.get_fitness_of_predictor(name, going, target_no)
            self.predictors[name].fitness.append(fitness)

    def get_fitness_of_predictor(self, predictor_name, going, target_no):
        """ Updates the fitness of one predictor """
        predictor = self.predictors[predictor_name]

        # going[k] e prediction[k] (k >= 1) referem-se ao mesmo step:
        # prediction[k] foi feita antes de se conhecer going[k].
        # O índice 0 de ambas as listas é apenas um valor inicial e é ignorado.
        # Usa as últimas `recall` semanas (janela móvel).
        last = min(len(going), len(predictor.prediction))
        first = max(1, last - self.recall)
        if last <= first:
            return predictor.fitness[-1]

        return self.fitness_function.fitness(going[first:last],
                                             predictor.prediction[first:last])

    def fittest_predictor(self, predictors=None):
        """ Returns the predictor with the highest current fitness """
        names = predictors if predictors is not None else self.predictors.keys()
        return max((self.predictors[name] for name in names),
                   key=lambda predictor: predictor.fitness[-1])

    def get_best_prediction(self, predictors=None):
        """ Get the latest prediction from the fittest predictor """
        return self.fittest_predictor(predictors).prediction[-1]

    def get_best_predictor(self, predictors=None):
        """ Get the fittest predictor: [name, fitness history, prediction history] """
        fittest = self.fittest_predictor(predictors)
        return [fittest.name, fittest.fitness, fittest.prediction]

    def get_fitness(self, predictor_name):
        """ Get the fitness of one predictor """
        return self.predictors[predictor_name].fitness

    #### Predictors
    def st_same_lw(self):
        """ Strategy 1. the same as last week's """
        last = len(self.agent.memory) - 1
        return self.agent.memory[last]

    def st_mirror_50_lw(self):
        """ Strategy 2. a mirror image around 50 of last week's """
        no_of_agents = self.agent.simulation.no_of_agents()
        last = len(self.agent.memory) - 1
        prediction = no_of_agents - self.agent.memory[last]
        if prediction < 0:
            prediction = 0
        return prediction

    def st_round_avg_4w(self):
        """ Strategy 3. a (rounded) average of the last four weeks """
        recall = len(self.agent.memory)
        if recall < 4:
            return round(np.mean(self.agent.memory))
        else:
            return round(np.mean(self.agent.memory[(recall - 4):]))

    def st_trend_8w(self):
        """ Strategy 4. the trend in last 8 weeks, bounded by [0,100] """
        recall = len(self.agent.memory)

        if recall < 7:
            return round(np.mean(self.agent.memory))
        else:
            return round(np.mean(self.agent.memory[(recall - 7):]))

    def st_same_2w(self):
        """ Strategy 5. the same as 2 weeks ago (2-period cycle detector) """
        recall = len(self.agent.memory)
        if recall < 2:
            return self.agent.random.randint(0, recall)
        else:
            return self.agent.memory[-2]

    def st_same_5w(self):
        """ Strategy 6. the same as 5 weeks ago (5-period cycle detector) """
        recall = len(self.agent.memory)
        if recall < 5:
            return self.agent.random.randint(0, recall)
        else:
            return self.agent.memory[-5]


class FitnessFunction:
    """Fitness Function for the el-farol bar model
       following:
       Rand, W., & Stonedahl, F. (2007). The El Farol bar problem and computational effort:
         Why people fail to use bars efficiently. Northwestern University, Evanston, IL.

       f(S,t) = sum_(i=t-L)^(t-1) abs(p(S,i) - a(i))
       Where: p(S,i) is the prediction of strategy S on time i and a(i) is the observed
       attendance on time i and L is the memory reacall lenght.
    """

    def __init__(self, owner):
        """ Fitness Function for the El Farol Bar Model Strategies """
        self.owner = owner

    def fitness(self, observed, predicted):
        """Calculate Strategy fitness """
        fitness = 0
        difference = []

        for psi, ai in zip(predicted, observed):
            difference.append(psi - ai)

        sum_diff = sum([abs(diff) for diff in difference])
        # quanto menor o erro, maior o fitness; erro zero => fitness máximo (1)
        fitness = 1 / (1 + sum_diff)

        return fitness
