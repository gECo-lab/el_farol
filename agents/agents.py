from EcoSimpy import DiscreteEventAgent
from .el_farol_bar_action_set import Strategy, RandomPlay, LikeCrowded, LikeSixtyPercent, MeanStrategy
import random

class Player(DiscreteEventAgent):

    # classe da estratégia usada pelo jogador (especializada pelas subclasses)
    strategy_class = Strategy

    def __init__(self, 
                 simulation, 
                 scenario,
                 agent_number, 
                 agent_def
                ):

        super().__init__(simulation,
                         scenario,
                         agent_number,
                         agent_def
                        )
        self.space = self.spaces["EFBGame"]
        
        # quantidade máxima de memória
        self.memory_recall = 10

        # indica se o agente já jogou algum step (para saber quando começa um novo run)
        self.has_played = False
        self.reset_state()


    def reset_state(self):
        """ Estado inicial do jogador: chamado na criação e no início de cada run
            (quando reset_each_run é true no scenarios.json) """
        self.payoff = 0
        self.other_play = ""

        # decisão atual
        self.my_play = "NOT GOING"

        # memória das frequências passadas: valor inicial entre 0 e a capacidade do bar
        self.memory = [random.randint(0, self.space.bar_capacity)]

        # estratégia nova => preditores com histórico de previsões e fitness zerado
        self.strategy = self.strategy_class(self, self.memory_recall)
        self.selected_predictor = ""
        self.predictor_fitness = 0.0
        self.predictor_prediction = 0

    def dev_step(self, this_step):
        """ No step 0 de um novo run, reinicia o estado do jogador """
        if this_step == 0 and self.has_played and self.active_scenario.reset_each_run:
            self.reset_state()
        self.has_played = True
        super().dev_step(this_step)

    def step(self):
        """ agent step """
        self.select_game()

    def select_game(self):
        """ The agent select a play from a strategy

        1. avalia o resultado do step anterior (payoff) e atualiza o fitness
           dos preditores com a frequência observada;
        2. faz as novas previsões e escolhe a jogada;
        3. registra o preditor usado, seu fitness atual e sua previsão.
        """
        self.game_payoff()
        self.my_play = self.strategy.select_game()
        name, fitness, prediction = self.strategy.selected_predictor()
        self.selected_predictor = name
        self.predictor_fitness = fitness[-1]
        self.predictor_prediction = prediction[-1]

    def play(self):
        """ The agent plays a strategy - method my_play """
        return self.my_play

    def game_payoff(self):
        """ Get the game payoff """
        self.payoff = self.strategy.payoff(self.my_play)

    def get_frequency(self, frequency):
        """"Get the frequency in the bar """
        self.memory.append(frequency)
        self.strategy.get_frequency(frequency)




class RandomPlayer(Player):
    """ A player that makes random decisions """
    strategy_class = RandomPlay

    def __init__(self, simulation, scenario, agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "RandomPlayer"

    def reset_state(self):
        super().reset_state()
        self.selected_predictor = "random"
        self.predictor_fitness = 1
        self.bar_capacity = self.space.bar_capacity
        self.comfort_limit = self.space.comfort_limit

    def select_game(self):
        """Random selection of the game"""
        self.selected_predictor = "random"
        self.predictor_fitness = 1
        self.predictor_prediction = random.randint(0, self.bar_capacity)
        
        if random.random() > .5:
            self.my_play = "GOING"
        else:
            self.my_play = "NOT GOING"



class LikeCrowdedPlayer(Player):
    """ A player that likes crowded bars """
    strategy_class = LikeCrowded

    def __init__(self, simulation, scenario,  agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "LikeCrowded"


class LikeSixtyPercentPlayer(Player):
    """ A player that hopes the bar is not crowded """
    strategy_class = LikeSixtyPercent

    def __init__(self, simulation, scenario,  agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "LikeSixtyPercent"



class MeanPlayer(Player):
    """ Agente baseado em média: prevê a frequência pela média da memória """
    strategy_class = MeanStrategy

    def __init__(self, simulation, scenario,  agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "Mean"





class TrendPlayer(Player):
    """ Agente seguidor de tendência """

    def step(self):

        mem = self.memory


        # memória insuficiente
        if len(mem) < 2:

            prediction = mem[-1]

        else:

            trend = mem[-1] - mem[-2]

            prediction = mem[-1] + trend


        # limita previsão
        prediction = max(0, min(100, prediction))

        self.last_prediction = prediction


        if prediction <= self.space.comfort_limit:

            self.my_play = "GOING"

        else:

            self.my_play = "NOT GOING"





class ContrarianPlayer(Player):
    """ Agente anti-manada: Calcula a media e toma a decisão contrária """

    def step(self):

        last_attendance = self.memory[-1]


        # acredita em reversão
        if last_attendance > self.space.comfort_limit:

            prediction = last_attendance - 20

        else:

            prediction = last_attendance + 20


        prediction = max(0, min(100, prediction))

        self.last_prediction = prediction


        if prediction <= self.space.comfort_limit:

            self.my_play = "GOING"

        else:

            self.my_play = "NOT GOING"





class GrudgerPlayer(Player):
    """ Agente intolerante à superlotação """

    def __init__(self, simulation, scenario, agent_number, agent_def):

        super().__init__(
            simulation,
            scenario,
            agent_number,
            agent_def
        )

    def reset_state(self):

        super().reset_state()

        # rodadas lotadas consecutivas
        self.overcrowded_count = 0

        # cooldown social
        self.cooldown = 0


    def step(self):

        # burnout social
        if self.cooldown > 0:

            # previsão simbólica
            self.last_prediction = 100

            self.my_play = "NOT GOING"

            self.cooldown -= 1

            return


        # comportamento normal
        prediction = sum(self.memory) / len(self.memory)

        self.last_prediction = prediction


        if prediction <= self.space.comfort_limit:

            self.my_play = "GOING"

        else:

            self.my_play = "NOT GOING"


    def get_frequency(self, frequency):

        super().get_frequency(frequency)


        # verifica lotação
        if frequency > self.space.comfort_limit:

            self.overcrowded_count += 1

        else:

            self.overcrowded_count = 0


        # perdeu a paciência
        if self.overcrowded_count >= 3:

            self.cooldown = 3

            self.overcrowded_count = 0




class FOMOPlayer(Player):
    """ Fear Of Missing Out """

    def __init__(self, simulation, scenario, agent_number, agent_def):

        super().__init__(
            simulation,
            scenario,
            agent_number,
            agent_def
        )

    def reset_state(self):

        super().reset_state()

        self.fomo_trigger = False


    def step(self):

        # impulso emocional
        if self.fomo_trigger:

            self.last_prediction = 0

            self.my_play = "GOING"

            self.fomo_trigger = False

            return


        # comportamento normal
        prediction = sum(self.memory) / len(self.memory)

        self.last_prediction = prediction


        if prediction <= self.space.comfort_limit:

            self.my_play = "GOING"

        else:

            self.my_play = "NOT GOING"


    def game_payoff(self, attendance):

        # calcula payoff primeiro
        super().game_payoff(attendance)

        comfort_limit = self.space.comfort_limit


        # arrependimento
        if (
            self.my_play == "NOT GOING"
            and attendance <= comfort_limit
        ):

            self.fomo_trigger = True




class ReactivePlayer(Player):
    """ Win-Stay Lose-Shift """

    def __init__(self, simulation, scenario, agent_number, agent_def):

        super().__init__(
            simulation,
            scenario    ,
            agent_number,
            agent_def
        )

    def reset_state(self):

        super().reset_state()

        # ação inicial aleatória
        self.last_action = random.choice([
            "GOING",
            "NOT GOING"
        ])

        # assume sucesso inicial
        self.last_result = 1


    def step(self):

        # venceu -> repete
        if self.last_result > 0:

            self.my_play = self.last_action

        # perdeu -> troca
        else:

            if self.last_action == "GOING":

                self.my_play = "NOT GOING"

            else:

                self.my_play = "GOING"


        # previsão simbólica
        if self.my_play == "GOING":

            self.last_prediction = 0

        else:

            self.last_prediction = 100


    def game_payoff(self, attendance):

        # salva payoff anterior
        old_payoff = self.payoff


        # usa payoff padrão
        super().game_payoff(attendance)


        # verifica resultado
        if self.payoff > old_payoff:

            self.last_result = 1

        else:

            self.last_result = -1


        # salva ação
        self.last_action = self.my_play




