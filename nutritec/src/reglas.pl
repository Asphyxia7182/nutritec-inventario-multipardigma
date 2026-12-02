% ============================================================
%  reglas.pl  -  Base de conocimiento del sistema Nutritec
%  Paradigma logico (SWI-Prolog)
%
%  Los HECHOS (producto/10 y proveedor/7) los genera Python a
%  partir de los CSV en un archivo aparte (hechos.pl).
%  Aqui solo viven las REGLAS.
% ============================================================

:- multifile producto/10, proveedor/7.
:- dynamic   producto/10, proveedor/7.

% producto(Codigo, Nombre, Categoria, StockActual, StockMinimo,
%          MermaMensual, SalidasMes, CostoUnitario, DiasVenc, ProvId)
% proveedor(Id, RazonSocial, Categoria, EntregaDias, Calificacion,
%           Activo, PedidoMinimo)

% ---------- Datos derivados ----------

stock_neto(Cod, Neto) :-
    producto(Cod, _, _, Actual, _, Merma, _, _, _, _),
    Neto is max(0, Actual - Merma).

tasa_merma(Cod, Tasa) :-
    producto(Cod, _, _, Actual, _, Merma, _, _, _, _),
    Actual > 0,
    Tasa is Merma / Actual * 100.

% ---------- Reglas de alerta ----------

% Urgente: stock neto <= 50% del minimo
reposicion_urgente(Cod) :-
    producto(Cod, _, _, _, Minimo, _, _, _, _, _),
    stock_neto(Cod, Neto),
    Neto =< Minimo * 0.5.

% Preventiva: entre el 50% del minimo (sin incluir) y el minimo
reposicion_preventiva(Cod) :-
    producto(Cod, _, _, _, Minimo, _, _, _, _, _),
    stock_neto(Cod, Neto),
    Neto > Minimo * 0.5,
    Neto =< Minimo.

% FEFO: vence en 15 dias o menos y todavia hay stock
riesgo_vencimiento(Cod) :-
    producto(Cod, _, _, _, _, _, _, _, Dias, _),
    Dias =< 15,
    stock_neto(Cod, Neto),
    Neto > 0.

% Merma mayor al 8%
merma_excesiva(Cod) :-
    tasa_merma(Cod, Tasa),
    Tasa > 8.0.

% ---------- Proveedores ----------

% Valido = activo, calificacion >= 4.0 y entrega <= 5 dias
proveedor_valido(Id, Categoria) :-
    proveedor(Id, _, Categoria, Entrega, Calif, true, _),
    Calif >= 4.0,
    Entrega =< 5.

% Lista de validos de una categoria, del mejor al peor:
% primero menor tiempo de entrega, y en empate mayor calificacion.
proveedores_validos_ordenados(Categoria, Ids) :-
    findall(k(Entrega, NegCalif, Id),
            ( proveedor_valido(Id, Categoria),
              proveedor(Id, _, Categoria, Entrega, Calif, _, _),
              NegCalif is -Calif ),
            Claves),
    msort(Claves, Ordenadas),
    findall(Id, member(k(_, _, Id), Ordenadas), Ids).

mejor_proveedor(Categoria, Id) :-
    proveedores_validos_ordenados(Categoria, [Id|_]).

% ---------- Cantidad a pedir ----------
% Objetivo = 150% del minimo (parte entera). Se pide lo que falta,
% pero nunca menos que el pedido minimo del proveedor.

cantidad_reposicion(Cod, 'NINGUNO', Cantidad) :-
    !,
    producto(Cod, _, _, _, Minimo, _, _, _, _, _),
    stock_neto(Cod, Neto),
    Cantidad is max(0, truncate(Minimo * 1.5) - Neto).
cantidad_reposicion(Cod, ProvId, Cantidad) :-
    producto(Cod, _, _, _, Minimo, _, _, _, _, _),
    stock_neto(Cod, Neto),
    proveedor(ProvId, _, _, _, _, _, PedidoMin),
    Faltante is max(0, truncate(Minimo * 1.5) - Neto),
    Cantidad is max(Faltante, PedidoMin).

datos_reposicion(Cod, ProvId, Cantidad) :-
    producto(Cod, _, Categoria, _, _, _, _, _, _, _),
    (   mejor_proveedor(Categoria, Mejor)
    ->  ProvId = Mejor
    ;   ProvId = 'NINGUNO'
    ),
    cantidad_reposicion(Cod, ProvId, Cantidad).

% ---------- Alertas ----------
% alerta(Codigo, Tipo, Prioridad, ProveedorId, Cantidad)

alerta(Cod, 'REPOSICION_URGENTE', 'ALTA', Prov, Cant) :-
    reposicion_urgente(Cod),
    datos_reposicion(Cod, Prov, Cant).

alerta(Cod, 'REPOSICION_PREVENTIVA', 'MEDIA', Prov, Cant) :-
    reposicion_preventiva(Cod),
    datos_reposicion(Cod, Prov, Cant).

alerta(Cod, 'RIESGO_VENCIMIENTO', 'ALTA', '-', 0) :-
    riesgo_vencimiento(Cod).

alerta(Cod, 'MERMA_EXCESIVA', 'MEDIA', '-', 0) :-
    merma_excesiva(Cod).

% ---------- Salida (la lee Python) ----------

emitir_alertas :-
    forall(
        producto(Cod, _, _, _, _, _, _, _, _, _),
        forall(
            alerta(Cod, Tipo, Prio, Prov, Cant),
            format('ALERTA|~w|~w|~w|~w|~w~n', [Cod, Tipo, Prio, Prov, Cant])
        )
    ).

emitir_validos :-
    findall(Cat, proveedor(_, _, Cat, _, _, _, _), Cats0),
    sort(Cats0, Cats),
    forall(
        member(Cat, Cats),
        (   proveedores_validos_ordenados(Cat, Ids),
            atomic_list_concat(Ids, ',', Texto),
            format('VALIDOS|~w|~w~n', [Cat, Texto])
        )
    ).

emitir_todo :-
    emitir_alertas,
    emitir_validos.
