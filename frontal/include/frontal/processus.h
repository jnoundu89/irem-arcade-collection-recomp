/*
 * frontal : relancer le jeu lui-même en processus enfant, à basse priorité (refonte, sous-lot M3 : le calcul des
 * aperçus des départs), et l'arrêter ; côté enfant, sortir seul quand le jeu qui l'a lancé n'est plus là.
 * Copyright (c) 2026, Mudora. GPL-3.0.
 *
 * Linux : posix_spawn de /proc/self/exe ; l'enfant baisse sa priorité (nice 10) et reçoit SIGTERM à la mort du parent
 * (PR_SET_PDEATHSIG), en plus de surveiller son numéro. Windows : CreateProcessW du module, BELOW_NORMAL, sans
 * fenêtre ; l'enfant attend sur le processus du parent.
 */
#ifndef FRONTAL_PROCESSUS_H
#define FRONTAL_PROCESSUS_H

/* Des places pour plusieurs enfants à la fois (2026-12-22 : les vitrines de tous les jeux calculées ensemble avant le
 * menu) ; un seul enfant par place. La place 0 est celle de l'API d'avant (les aperçus, une vitrine en jouant). */
#define PROCESSUS_PLACES 17

/* Lance l'exécutable courant avec ces arguments (args[0] est ignoré, terminé par NULL) ; « --parent PID » est ajouté.
 * Rend 0, ou -1. Un seul enfant à la fois. */
int processus_lancer(const char *const *args);
/* 1 si l'enfant tourne encore */
int processus_en_cours(void);
/* Arrête l'enfant s'il tourne (et attend sa fin) */
void processus_arreter(void);
/* Les mêmes, à une place (0 à PROCESSUS_PLACES - 1) */
int processus_lancer_a(int place, const char *const *args);
int processus_en_cours_a(int place);
void processus_arreter_a(int place);
/* Côté enfant : basse priorité, et la surveillance du parent dont le numéro est donné */
void processus_enfant(unsigned long parent);
/* Côté enfant : 1 si le parent est toujours là */
int processus_parent_vivant(void);

#endif
