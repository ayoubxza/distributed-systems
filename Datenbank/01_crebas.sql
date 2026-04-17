/*==============================================================*/
/* DBMS name:      PostgreSQL 9.x                               */
/* Created on:     11.12.2024 16:49:04                          */
/*==============================================================*/

/*
drop index BEEINHALTET_FK;

drop index MATRIXVALUES_PK;

drop table MatrixValues;

drop index METADATEN_PK;

drop table MetaDaten;
*/

/*==============================================================*/
/* Table: MatrixValues                                          */
/*==============================================================*/
create table MatrixValues (
   matrixID             INT4                 not null,
   MatrixValuesID       SERIAL not null,
   values               INT4                 null,
   reihenIndex          INT4                 null,
   spaltenIndex         INT4                 null,
   constraint PK_MATRIXVALUES primary key (MatrixValuesID)
);

/*==============================================================*/
/* Index: MATRIXVALUES_PK                                       */
/*==============================================================*/
create unique index MATRIXVALUES_PK on MatrixValues (
MatrixValuesID
);

/*==============================================================*/
/* Index: BEEINHALTET_FK                                        */
/*==============================================================*/
create  index BEEINHALTET_FK on MatrixValues (
matrixID
);

/*==============================================================*/
/* Table: MetaDaten                                             */
/*==============================================================*/
create table MetaDaten (
   matrixID             SERIAL not null,
   zeilen               INT4                 null,
   spalten              INT4                 null,
   constraint PK_METADATEN primary key (matrixID)
);

/*==============================================================*/
/* Index: METADATEN_PK                                          */
/*==============================================================*/
create unique index METADATEN_PK on MetaDaten (
matrixID
);

alter table MatrixValues
   add constraint FK_MATRIXVA_BEEINHALT_METADATE foreign key (matrixID)
      references MetaDaten (matrixID)
      on delete restrict on update restrict;

