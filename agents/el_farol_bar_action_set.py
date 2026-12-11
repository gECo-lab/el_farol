# -*- coding: utf-8 -*-
""" Basic Strategy Class implementation """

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
        predictors_to_select = self.agent.random.sample(range(0, no_of_predictors), half_of_predictors)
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




class RandomPlay(Strategy):
    """ Strategy under random """
    def __init__(self, agent, recall):
        super().__init__(agent, recall)
        self.strategy_name = "random"

    def select_strategy(self):
        """ Random Strategy """
        return self.agent.random.choice(self.STRATEGY)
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
        self.memory = [self.agent.random.randint(0, self.agent.space.bar_capacity)]


    def set_all_predictors(self):
        """ Usa apenas o preditor de média da memória """
        self.prediction_model.predictors[self.PREDICTOR_NAME] = Predictor(
            name=self.PREDICTOR_NAME,
            function=self.mean_of_memory,
            fitness=[self.agent.random.random()],
            prediction=[self.agent.random.randint(0, self.agent.space.bar_capacity)]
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



class TrendStrategy(Strategy):
    """ Strategy based on the trend of the last two attendances

        O agente calcula a tendência como a variação entre as duas últimas
        frequências observadas no bar:

            tendência = f(t-1) - f(t-2)
            previsão  = f(t-1) + tendência      (limitada a [0, bar_capacity])

        Seguidor de tendência: vai ao bar se a previsão for maior ou igual
        à última frequência observada (isto é, se a tendência estimada de
        frequentadores não é de queda).
    """
    PREDICTOR_NAME = "st_trend_2w"

    def __init__(self, agent, recall):
        super().__init__(agent, recall)
        self.strategy_name = "trend"
        self.strategy = self.STRATEGY[0]

    def set_all_predictors(self):
        """ Usa apenas o preditor de tendência das duas últimas frequências """
        self.prediction_model.predictors[self.PREDICTOR_NAME] = Predictor(
            name=self.PREDICTOR_NAME,
            function=self.trend_prediction,
            fitness=[self.agent.random.random()],
            prediction=[self.agent.random.randint(0, self.agent.space.bar_capacity)]
        )
        self.predictors = [self.PREDICTOR_NAME]

    def trend(self):
        """ Tendência: variação entre as duas últimas frequências da memória """
        memory = self.agent.memory
        if len(memory) < 2:
            return 0
        return memory[-1] - memory[-2]

    def trend_prediction(self):
        """ Previsão: última frequência + tendência, limitada a [0, bar_capacity] """
        prediction = self.agent.memory[-1] + self.trend()
        return max(0, min(self.agent.space.bar_capacity, prediction))

    def select_strategy(self):
        """ Trend Strategy: vai se a previsão >= última frequência observada """
        self.prediction_model.make_prediction(self.predictors)
        prediction = self.prediction_model.get_best_prediction(self.predictors)

        if prediction >= self.agent.memory[-1]:
            self.strategy = self.STRATEGY[0]
        else:
            self.strategy = self.STRATEGY[1]

        return self.strategy

    def payoff(self, agent_play):
        """ Payoff: ganha se foi e a frequência não caiu, ou se não foi e ela caiu """
        self.update_fitness()
        if len(self.frequency) < 2:
            return 0
        not_falling = self.frequency[-1] >= self.frequency[-2]
        if agent_play == 'GOING':
            return 1 if not_falling else -1
        return -1 if not_falling else 1


class ContrarianStrategy(Strategy):
    """ Contrarian (anti-manada) strategy

        O agente acredita em reversão da frequência:
        - se a última frequência ficou acima do limite de conforto,
          prevê que ela vai cair:   previsão = f(t-1) - reversal
        - caso contrário, prevê que ela vai subir: previsão = f(t-1) + reversal
        (previsão limitada a [0, bar_capacity])

        Vai ao bar se a previsão não ultrapassa o limite de conforto.
    """
    PREDICTOR_NAME = "st_contrarian"

    def __init__(self, agent, recall, reversal=20):
        self.reversal = reversal
        super().__init__(agent, recall)
        self.strategy_name = "contrarian"
        self.strategy = self.STRATEGY[0]
        self.target_no = self.agent.space.comfort_limit

    def set_all_predictors(self):
        """ Usa apenas o preditor de reversão """
        self.prediction_model.predictors[self.PREDICTOR_NAME] = Predictor(
            name=self.PREDICTOR_NAME,
            function=self.contrarian_prediction,
            fitness=[self.agent.random.random()],
            prediction=[self.agent.random.randint(0, self.agent.space.bar_capacity)]
        )
        self.predictors = [self.PREDICTOR_NAME]

    def contrarian_prediction(self):
        """ Previsão: reversão da última frequência em torno do limite de conforto """
        last_attendance = self.agent.memory[-1]
        if last_attendance > self.agent.space.comfort_limit:
            prediction = last_attendance - self.reversal
        else:
            prediction = last_attendance + self.reversal
        return max(0, min(self.agent.space.bar_capacity, prediction))

    def select_strategy(self):
        """ Contrarian Strategy: vai se a previsão <= limite de conforto """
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


class GrudgerStrategy(Strategy):
    """ Grudger strategy: agente intolerante à superlotação

        O agente prevê a frequência pela média de todas as frequências
        da memória e vai ao bar se a previsão não ultrapassa o limite de
        conforto. Porém, guarda rancor: se o bar ficar lotado (acima do
        limite de conforto) por `patience` rodadas consecutivas, ele perde
        a paciência e fica `cooldown_length` rodadas sem ir ao bar.
    """
    PREDICTOR_NAME = "st_grudger_mean"

    def __init__(self, agent, recall, patience=3, cooldown_length=3):
        super().__init__(agent, recall)
        self.strategy_name = "grudger"
        self.strategy = self.STRATEGY[0]
        self.target_no = self.agent.space.comfort_limit
        self.patience = patience
        self.cooldown_length = cooldown_length
        # rodadas lotadas consecutivas
        self.overcrowded_count = 0
        # rodadas restantes de "burnout social"
        self.cooldown = 0

    def set_all_predictors(self):
        """ Usa apenas o preditor de média da memória """
        self.prediction_model.predictors[self.PREDICTOR_NAME] = Predictor(
            name=self.PREDICTOR_NAME,
            function=self.mean_of_memory,
            fitness=[self.agent.random.random()],
            prediction=[self.agent.random.randint(0, self.agent.space.bar_capacity)]
        )
        self.predictors = [self.PREDICTOR_NAME]

    def mean_of_memory(self):
        """ Previsão: média de todas as frequências na memória do agente """
        return sum(self.agent.memory) / len(self.agent.memory)

    def get_frequency(self, frequency):
        """ Registra a frequência e atualiza o rancor do agente """
        super().get_frequency(frequency)

        if frequency > self.target_no:
            self.overcrowded_count += 1
        else:
            self.overcrowded_count = 0

        # perdeu a paciência
        if self.overcrowded_count >= self.patience:
            self.cooldown = self.cooldown_length
            self.overcrowded_count = 0

    def select_strategy(self):
        """ Grudger Strategy: não vai durante o cooldown; fora dele,
            vai se a média prevista <= limite de conforto """
        # a previsão é sempre feita, para manter o histórico do preditor
        self.prediction_model.make_prediction(self.predictors)
        prediction = self.prediction_model.get_best_prediction(self.predictors)

        if self.cooldown > 0:
            self.cooldown -= 1
            self.strategy = self.STRATEGY[1]
        elif prediction <= self.target_no:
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


class FOMOStrategy(Strategy):
    """ FOMO (Fear Of Missing Out) strategy

        O agente prevê a frequência pela média de todas as frequências
        da memória e vai ao bar se a previsão não ultrapassa o limite de
        conforto. Porém, se ele não foi e o bar estava confortável
        (arrependimento), na rodada seguinte vai por impulso, sem olhar
        a previsão.
    """
    PREDICTOR_NAME = "st_fomo_mean"

    def __init__(self, agent, recall):
        super().__init__(agent, recall)
        self.strategy_name = "fomo"
        self.strategy = self.STRATEGY[0]
        self.target_no = self.agent.space.comfort_limit
        # impulso emocional para a próxima rodada
        self.fomo_trigger = False

    def set_all_predictors(self):
        """ Usa apenas o preditor de média da memória """
        self.prediction_model.predictors[self.PREDICTOR_NAME] = Predictor(
            name=self.PREDICTOR_NAME,
            function=self.mean_of_memory,
            fitness=[self.agent.random.random()],
            prediction=[self.agent.random.randint(0, self.agent.space.bar_capacity)]
        )
        self.predictors = [self.PREDICTOR_NAME]

    def mean_of_memory(self):
        """ Previsão: média de todas as frequências na memória do agente """
        return sum(self.agent.memory) / len(self.agent.memory)

    def select_strategy(self):
        """ FOMO Strategy: vai por impulso se se arrependeu na rodada
            anterior; senão, vai se a média prevista <= limite de conforto """
        # a previsão é sempre feita, para manter o histórico do preditor
        self.prediction_model.make_prediction(self.predictors)
        prediction = self.prediction_model.get_best_prediction(self.predictors)

        if self.fomo_trigger:
            self.fomo_trigger = False
            self.strategy = self.STRATEGY[0]
        elif prediction <= self.target_no:
            self.strategy = self.STRATEGY[0]
        else:
            self.strategy = self.STRATEGY[1]

        return self.strategy

    def payoff(self, agent_play):
        """ Payoff: ganha se foi e o bar estava confortável, ou se não foi e estava lotado.
            Se não foi e o bar estava confortável, arma o impulso FOMO. """
        self.update_fitness()
        comfortable = self.frequency[-1] <= self.target_no
        if agent_play == 'GOING':
            return 1 if comfortable else -1
        # arrependimento: ficou em casa e o bar estava bom
        if comfortable:
            self.fomo_trigger = True
            return -1
        return 1


class ReactiveStrategy(Strategy):
    """ Reactive (Win-Stay, Lose-Shift) strategy

        O agente não usa a previsão para decidir: repete a última jogada
        se ela deu payoff positivo e troca de jogada se deu payoff negativo.
        Na primeira rodada a jogada é aleatória.

        O preditor (mesma frequência da última rodada) é mantido apenas
        para registro da previsão e do fitness, como nos demais agentes.
    """
    PREDICTOR_NAME = "st_reactive_lw"

    def __init__(self, agent, recall):
        super().__init__(agent, recall)
        self.strategy_name = "reactive"
        self.target_no = self.agent.space.comfort_limit
        # ação inicial aleatória; assume sucesso inicial
        self.last_action = self.agent.random.choice(self.STRATEGY)
        self.last_result = 1
        # só aprende com jogadas escolhidas por esta estratégia
        self.has_decided = False

    def set_all_predictors(self):
        """ Usa apenas o preditor 'mesma frequência da última rodada' """
        self.prediction_model.predictors[self.PREDICTOR_NAME] = Predictor(
            name=self.PREDICTOR_NAME,
            function=self.same_as_last_week,
            fitness=[self.agent.random.random()],
            prediction=[self.agent.random.randint(0, self.agent.space.bar_capacity)]
        )
        self.predictors = [self.PREDICTOR_NAME]

    def same_as_last_week(self):
        """ Previsão: a mesma frequência da última rodada """
        return self.agent.memory[-1]

    def select_strategy(self):
        """ Win-Stay, Lose-Shift: venceu -> repete; perdeu -> troca """
        # a previsão é feita apenas para manter o histórico do preditor
        self.prediction_model.make_prediction(self.predictors)

        if self.last_result > 0:
            self.strategy = self.last_action
        elif self.last_action == self.STRATEGY[0]:
            self.strategy = self.STRATEGY[1]
        else:
            self.strategy = self.STRATEGY[0]

        self.has_decided = True
        return self.strategy

    def payoff(self, agent_play):
        """ Payoff: ganha se foi e o bar estava confortável, ou se não foi e estava lotado.
            Guarda a jogada e o resultado para a próxima decisão. """
        self.update_fitness()
        comfortable = self.frequency[-1] <= self.target_no
        if agent_play == 'GOING':
            result = 1 if comfortable else -1
        else:
            result = -1 if comfortable else 1

        if self.has_decided:
            self.last_action = agent_play
            self.last_result = result

        return result
